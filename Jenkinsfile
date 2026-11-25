pipeline {
    agent any

    options {
        timestamps()
        skipDefaultCheckout(true)
    }

    environment {
        IMAGE_NAME = "ai-document-summarizer"
        DOCKERHUB_REPO = "nehadocker67/ai-document-summarizer"
    }

    stages {

        stage('Checkout Code') {
            steps {
                checkout scm
                echo 'GitHub checkout successful!'
            }
        }

        stage('Run Python 3.12 Tests') {
            steps {
                sh '''
                    set -eu

                    TEST_CONTAINER="python-test-${BUILD_NUMBER}"

                    docker rm -f "$TEST_CONTAINER" 2>/dev/null || true

                    docker run -d \
                        --name "$TEST_CONTAINER" \
                        python:3.12-slim sleep infinity

                    docker exec "$TEST_CONTAINER" mkdir -p /workspace

                    docker cp "$WORKSPACE/." "$TEST_CONTAINER:/workspace/"

                    docker exec -w /workspace "$TEST_CONTAINER" \
                        python -m pip install --upgrade pip

                    docker exec -w /workspace "$TEST_CONTAINER" \
                        pip install --no-cache-dir torch \
                        --index-url https://download.pytorch.org/whl/cpu

                    docker exec -w /workspace "$TEST_CONTAINER" \
                        pip install --no-cache-dir -r requirements.txt

                    docker exec -w /workspace "$TEST_CONTAINER" \
                        python -m pytest -v

                    docker rm -f "$TEST_CONTAINER"
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build \
                        -t ${IMAGE_NAME}:${BUILD_NUMBER} \
                        -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Push Image to Docker Hub') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhubloginnew',
                        usernameVariable: 'DOCKERHUB_USER',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu

                        echo "$DOCKERHUB_TOKEN" | docker login \
                            -u "$DOCKERHUB_USER" \
                            --password-stdin

                        docker tag ${IMAGE_NAME}:${BUILD_NUMBER} \
                            ${DOCKERHUB_REPO}:${BUILD_NUMBER}

                        docker tag ${IMAGE_NAME}:latest \
                            ${DOCKERHUB_REPO}:latest

                        docker push ${DOCKERHUB_REPO}:${BUILD_NUMBER}

                        docker push ${DOCKERHUB_REPO}:latest

                        docker logout
                    '''
                }
            }
        }
    }

    post {
        always {
            sh '''
                docker rm -f python-test-${BUILD_NUMBER} 2>/dev/null || true
            '''
        }

        success {
            echo 'SUCCESS: GitHub checkout, Python tests, Docker build and Docker Hub push completed!'
        }

        failure {
            echo 'FAILED: Check Jenkins Console Output.'
        }
    }
}