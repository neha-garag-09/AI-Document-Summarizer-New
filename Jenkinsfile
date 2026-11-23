pipeline {

    agent any

    environment {

        IMAGE_NAME = "ai-document-summarizer"

        CONTAINER_NAME = "ai-summarizer"

    }

    stages {

        stage('Checkout Code') {

            steps {

                checkout scm

            }

        }


        stage('Install Python Dependencies') {

            steps {

                sh '''
                    python3 -m venv .jenkins-venv

                    . .jenkins-venv/bin/activate

                    pip install --upgrade pip

                    pip install torch --index-url https://download.pytorch.org/whl/cpu

                    pip install -r requirements.txt
                '''

            }

        }


        stage('Run Tests') {

            steps {

                sh '''
                    . .jenkins-venv/bin/activate

                    pytest -v
                '''

            }

        }


        stage('Build Docker Image') {

            steps {

                sh '''
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .

                    docker tag ${IMAGE_NAME}:${BUILD_NUMBER} ${IMAGE_NAME}:latest
                '''

            }

        }


        stage('Deploy to AWS EC2') {

            steps {

                sh '''
                    docker rm -f ${CONTAINER_NAME} || true

                    docker run -d \
                    --restart unless-stopped \
                    --name ${CONTAINER_NAME} \
                    -p 80:5000 \
                    -v hf-cache:/cache/huggingface \
                    ${IMAGE_NAME}:latest
                '''

            }

        }

    }

    post {

        success {

            echo 'Application deployed successfully!'

        }

        failure {

            echo 'Pipeline failed. Check Jenkins console output.'

        }

    }

}