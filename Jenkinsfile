pipeline {
    agent any

    options {
        timestamps()
        skipDefaultCheckout(true)
    }

    environment {
        IMAGE_NAME = "ai-document-summarizer"
        DOCKERHUB_REPO = "nehadocker67/ai-document-summarizer"
        AWS_HOST = "35.154.161.234"
    }

    stages {

        // STAGE 1: Checkout code from GitHub
        stage('Checkout Code') {
            steps {
                checkout scm
                echo 'GitHub checkout successful!'
            }
        }

        // STAGE 2: Test SSH connection to AWS
        stage('Test AWS SSH Connection') {
            steps {
                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'awsdeploykey',
                        keyFileVariable: 'SSH_KEY',
                        usernameVariable: 'SSH_USER'
                    )
                ]) {
                    sh '''
                        set -eu

                        mkdir -p "$HOME/.ssh"
                        chmod 700 "$HOME/.ssh"

                        ssh -i "$SSH_KEY" \
                            -o BatchMode=yes \
                            -o StrictHostKeyChecking=accept-new \
                            "$SSH_USER@$AWS_HOST" \
                            "whoami && docker --version && docker ps"
                    '''
                }
            }
        }

        // STAGE 3: Run Python tests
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

        // STAGE 4: Build Docker image
        stage('Build Docker Image') {
            steps {
                sh '''
                    set -eu

                    docker build \
                        -t ${IMAGE_NAME}:${BUILD_NUMBER} \
                        -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        // STAGE 5: Push image to Docker Hub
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

        // STAGE 6: Deploy application to AWS EC2
        stage('Deploy to AWS EC2') {
            steps {
                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'awsdeploykey',
                        keyFileVariable: 'SSH_KEY',
                        usernameVariable: 'SSH_USER'
                    )
                ]) {
                    sh '''
                        set -eu

                        mkdir -p "$HOME/.ssh"
                        chmod 700 "$HOME/.ssh"

                        ssh -i "$SSH_KEY" \
                            -o BatchMode=yes \
                            -o StrictHostKeyChecking=accept-new \
                            "$SSH_USER@$AWS_HOST" \
                            "set -eu;
                             docker pull ${DOCKERHUB_REPO}:${BUILD_NUMBER};
                             docker stop ai-summarizer || true;
                             docker rm ai-summarizer || true;
                             docker run -d \
                                --restart unless-stopped \
                                --name ai-summarizer \
                                --env-file /home/ubuntu/.ai-summarizer.env \
                                -p 80:5000 \
                                ${DOCKERHUB_REPO}:${BUILD_NUMBER};
                             docker ps"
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
            echo 'SUCCESS: CI/CD pipeline completed. Application deployed to AWS EC2!'
        }

        failure {
            echo 'FAILED: Check Jenkins Console Output.'
        }
    }
}
