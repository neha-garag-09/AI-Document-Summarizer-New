import re
import fitz
import os
import json
import base64
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from flask import Flask, render_template, request, jsonify
from transformers import pipeline as hf_pipeline
from werkzeug.exceptions import RequestEntityTooLarge


app = Flask(__name__)

# ==========================================
# CONFIGURATION
# ==========================================

MAX_FILE_SIZE = 10 * 1024 * 1024

app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

MODEL_NAME = "sshleifer/distilbart-cnn-12-6"

summarizer = None
tokenizer = None


# ==========================================
# LOAD AI MODEL
# ==========================================

def load_model():

    global summarizer, tokenizer

    if summarizer is None:

        print("Loading AI summarization model...")

        summarizer = hf_pipeline(
            "summarization",
            model=MODEL_NAME,
            device=-1
        )

        tokenizer = summarizer.tokenizer

        print("AI model loaded successfully!")


# ==========================================
# EXTRACT TEXT FROM DOCUMENT
# ==========================================

def extract_text(file):

    filename = file.filename.lower()

    # PDF extraction
    if filename.endswith(".pdf"):

        content = file.read()

        if not content.startswith(b"%PDF"):
            raise ValueError("Invalid PDF file.")

        try:

            document = fitz.open(
                stream=content,
                filetype="pdf"
            )

            extracted_pages = []

            for page_number, page in enumerate(document):

                page_text = page.get_text("text")

                if page_text.strip():

                    extracted_pages.append(
                        page_text
                    )

            document.close()

            return "\n\n".join(extracted_pages)

        except Exception as error:

            raise ValueError(
                "Unable to read this PDF document."
            ) from error

    # TXT extraction
    elif filename.endswith(".txt"):

        content = file.read()

        try:

            return content.decode("utf-8")

        except UnicodeDecodeError:

            return content.decode("latin-1")

    else:

        raise ValueError(
            "Only PDF and TXT files are supported."
        )


# ==========================================
# SPLIT DOCUMENT INTO TOKEN-BASED CHUNKS
# ==========================================

def split_text(
    text,
    max_tokens=800,
    overlap_tokens=80
):

    load_model()

    words = re.findall(r"\S+", text)

    chunks = []

    current_tokens = []

    for index, word in enumerate(words):

        # Preserve word spacing when tokenizing
        if index == 0:
            word_text = word
        else:
            word_text = " " + word

        word_tokens = tokenizer.encode(
            word_text,
            add_special_tokens=False
        )

        if not word_tokens:
            continue

        # Handle unusually long words
        if len(word_tokens) > max_tokens:

            if current_tokens:

                chunks.append(
                    tokenizer.decode(
                        current_tokens,
                        skip_special_tokens=True
                    )
                )

                current_tokens = []

            for i in range(
                0,
                len(word_tokens),
                max_tokens
            ):

                part = word_tokens[i:i + max_tokens]

                chunks.append(
                    tokenizer.decode(
                        part,
                        skip_special_tokens=True
                    )
                )

            continue

        # Check whether the next word exceeds the limit
        if len(current_tokens) + len(word_tokens) > max_tokens:

            chunks.append(
                tokenizer.decode(
                    current_tokens,
                    skip_special_tokens=True
                )
            )

            # Carry some previous content into the next chunk
            current_tokens = current_tokens[-overlap_tokens:]

        current_tokens.extend(word_tokens)

    # Add the remaining content
    if current_tokens:

        chunks.append(
            tokenizer.decode(
                current_tokens,
                skip_special_tokens=True
            )
        )

    return [
        chunk for chunk in chunks
        if chunk.strip()
    ]


# ==========================================
# AI SUMMARIZATION
# ==========================================

def summarize_text(text, mode="medium"):

    load_model()

    # Longer generation settings
    settings = {

        "short": {
            "max_new_tokens": 100,
            "min_new_tokens": 25
        },

        "medium": {
            "max_new_tokens": 180,
            "min_new_tokens": 45
        },

        "detailed": {
            "max_new_tokens": 260,
            "min_new_tokens": 70
        }

    }

    options = settings.get(
        mode,
        settings["medium"]
    )

    # Divide the complete document
    chunks = split_text(
        text,
        max_tokens=800,
        overlap_tokens=80
    )

    if not chunks:

        raise ValueError(
            "No readable content found."
        )

    summaries = []

    total_chunks = len(chunks)

    print(
        f"Document divided into {total_chunks} sections."
    )

    # Summarize every section
    for index, chunk in enumerate(chunks):

        print(
            f"Processing section {index + 1}/{total_chunks}"
        )

        result = summarizer(

            chunk,

            max_new_tokens=options["max_new_tokens"],

            min_new_tokens=options["min_new_tokens"],

            do_sample=False,

            truncation=True,

            no_repeat_ngram_size=3,

            repetition_penalty=1.2

        )

        section_summary = result[0]["summary_text"]

        if section_summary.strip():

            summaries.append(section_summary.strip())

    # Combine all section summaries
    final_summary = "\n\n".join(summaries)

    print("Document summarization completed!")

    return final_summary, total_chunks


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# SUMMARIZATION API
# ==========================================

@app.route("/api/summarize", methods=["POST"])
def summarize():

    try:

        # Check whether a file was uploaded
        if "file" not in request.files:

            return jsonify({
                "success": False,
                "error": "Please upload a document."
            }), 400

        file = request.files["file"]

        if not file.filename:

            return jsonify({
                "success": False,
                "error": "Please select a file."
            }), 400

        # Check file size
        file.seek(0, 2)

        file_size = file.tell()

        file.seek(0)

        if file_size > MAX_FILE_SIZE:

            return jsonify({
                "success": False,
                "error": "File size exceeded! Maximum allowed size is 10 MB."
            }), 413

        # Check extension
        if not file.filename.lower().endswith((".pdf", ".txt")):

            return jsonify({
                "success": False,
                "error": "Only PDF and TXT files are supported."
            }), 400

        # Get summary mode
        mode = request.form.get(
            "mode",
            "medium"
        )

        if mode not in ["short", "medium", "detailed"]:

            mode = "medium"

        # Extract document content
        print("Extracting document text...")

        extracted_text = extract_text(file)

        if not extracted_text.strip():

            return jsonify({
                "success": False,
                "error": "No readable text found in the document. If this is a scanned PDF, OCR is required."
            }), 400

        # Count original words
        original_words = len(
            extracted_text.split()
        )

        print(
            f"Original document contains {original_words} words."
        )

        # Generate summary
        print("Starting AI summarization...")

        summary, chunks_processed = summarize_text(
            extracted_text,
            mode
        )

        # Count summary words
        summary_words = len(
            summary.split()
        )

        # Calculate reduction percentage
        reduction = round(
            (
                1 - summary_words / original_words
            ) * 100,
            2
        ) if original_words else 0

        # Return results
        return jsonify({

            "success": True,

            "summary": summary,

            "original_words": original_words,

            "summary_words": summary_words,

            "reduction": reduction,

            "chunks_processed": chunks_processed

        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception(
            "Document summarization failed"
        )

        return jsonify({
            "success": False,
            "error": "Unable to summarize the document. Please try again."
        }), 500


# ==========================================
# FILE SIZE ERROR HANDLER
# ==========================================

@app.errorhandler(413)
@app.errorhandler(RequestEntityTooLarge)
def file_too_large(error):

    return jsonify({

        "success": False,

        "error": "File size exceeded! Maximum allowed file size is 10 MB."

    }), 413

# ==========================================
# DEVOPS DASHBOARD ROUTES
# ==========================================

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/pipeline")
def pipeline():
    return render_template("pipeline.html")


@app.route("/github")
def github():
    return render_template("github.html")


@app.route("/jenkins")
def jenkins():
    return render_template("jenkins.html")


@app.route("/docker")
def docker():
    return render_template("docker.html")


@app.route("/aws")
def aws():
    return render_template("aws.html")


@app.route("/about")
def about():
    return render_template("about.html")

# ==========================================
# LIVE JENKINS API
# ==========================================

@app.route("/api/jenkins-status")
def jenkins_status():

    try:
        jenkins_url = os.environ.get("JENKINS_URL", "").rstrip("/")
        username = os.environ.get("JENKINS_USER", "")
        token = os.environ.get("JENKINS_API_TOKEN", "")

        if not all([jenkins_url, username, token]):
            return jsonify({
                "success": False,
                "error": "Jenkins configuration is missing."
            }), 503

        job_url = (
            f"{jenkins_url}/job/AI-Document-Summarizer-CI/api/json"
            "?tree=name,url,color,lastBuild[number,result,timestamp,duration,url],"
            "lastSuccessfulBuild[number,result,timestamp,duration,url]"
        )

        credentials = f"{username}:{token}".encode("utf-8")

        authorization = base64.b64encode(
            credentials
        ).decode("ascii")

        req = Request(
            job_url,
            headers={
                "Authorization": f"Basic {authorization}",
                "Accept": "application/json"
            }
        )

        with urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        build = data.get("lastBuild")

        return jsonify({
            "success": True,
            "job_name": data.get("name"),
            "job_url": data.get("url"),
            "job_color": data.get("color"),
            "last_build": build,
            "last_successful_build": data.get("lastSuccessfulBuild")
        })

    except HTTPError as error:
        app.logger.error("Jenkins API HTTP error: %s", error.code)

        return jsonify({
            "success": False,
            "error": f"Jenkins returned HTTP {error.code}."
        }), 502

    except (URLError, TimeoutError):
        app.logger.exception("Unable to connect to Jenkins")

        return jsonify({
            "success": False,
            "error": "Unable to connect to Jenkins."
        }), 502

    except Exception:
        app.logger.exception("Jenkins API request failed")

        return jsonify({
            "success": False,
            "error": "Unable to retrieve Jenkins information."
        }), 500


# ==========================================
# LIVE DOCKER HUB API
# ==========================================

@app.route("/api/dockerhub-status")
def dockerhub_status():

    try:
        api_url = (
            "https://hub.docker.com/v2/repositories/"
            "nehadocker67/ai-document-summarizer/tags?page_size=100"
        )

        req = Request(
            api_url,
            headers={"Accept": "application/json"}
        )

        with urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        tags = []

        for item in data.get("results", []):

            tags.append({
                "name": item.get("name"),
                "last_updated": item.get("last_updated"),
                "size_bytes": item.get("full_size", 0),
                "size_mib": round(
                    item.get("full_size", 0) / (1024 * 1024), 2
                )
            })

        return jsonify({
            "success": True,
            "repository": "nehadocker67/ai-document-summarizer",
            "total_tags": data.get("count", len(tags)),
            "tags": tags
        })

    except Exception:
        app.logger.exception("Docker Hub API request failed")

        return jsonify({
            "success": False,
            "error": "Unable to retrieve Docker Hub information."
        }), 502

# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=False

    )
