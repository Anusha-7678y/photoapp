import os
import uuid
from datetime import datetime, timedelta, timezone

import requests
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
from azure.storage.blob import (
    BlobServiceClient,
    BlobSasPermissions,
    generate_blob_sas,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "gif", "webp"}

def get_setting(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing App Setting: {name}")
    return value

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/", methods=["GET", "POST"])
def home():
    image_url = None
    objects = []
    message = None
    error = None

    if request.method == "POST":
        uploaded_file = request.files.get("photo")

        if not uploaded_file or uploaded_file.filename == "":
            error = "Please choose an image first."
        elif not allowed_file(uploaded_file.filename):
            error = "Please upload a JPG, PNG, BMP, GIF, or WEBP image."
        else:
            try:
                image_data = uploaded_file.read()
                if not image_data:
                    raise ValueError("The selected file is empty.")

                # 1. Save the original upload to private Azure Blob Storage.
                connection_string = get_setting("AZURE_STORAGE_CONNECTION_STRING")
                container_name = get_setting("CONTAINER_NAME")
                blob_service = BlobServiceClient.from_connection_string(connection_string)
                container_client = blob_service.get_container_client(container_name)

                # Create the container if it does not already exist.
                try:
                    container_client.create_container()
                except Exception:
                    pass

                original_name = secure_filename(uploaded_file.filename)
                blob_name = f"{uuid.uuid4().hex}_{original_name}"
                blob_client = container_client.get_blob_client(blob_name)
                blob_client.upload_blob(image_data, overwrite=False)

                # Create a temporary read-only link so the private image can be displayed.
                account_name = blob_service.account_name
                account_key = blob_service.credential.account_key
                if not account_key:
                    raise RuntimeError(
                        "Could not read the storage account key. Check your storage connection string."
                    )

                sas_token = generate_blob_sas(
                    account_name=account_name,
                    container_name=container_name,
                    blob_name=blob_name,
                    account_key=account_key,
                    permission=BlobSasPermissions(read=True),
                    expiry=datetime.now(timezone.utc) + timedelta(hours=1),
                )
                image_url = f"{blob_client.url}?{sas_token}"

                # 2. Call Azure AI Vision directly from this Web App.
                vision_endpoint = get_setting("VISION_ENDPOINT").rstrip("/")
                vision_key = get_setting("VISION_KEY")
                vision_url = vision_endpoint + "/computervision/imageanalysis:analyze"
                params = {
                    "api-version": "2024-02-01",
                    "features": "objects",
                }
                headers = {
                    "Ocp-Apim-Subscription-Key": vision_key,
                    "Content-Type": "application/octet-stream",
                }

                response = requests.post(
                    vision_url,
                    params=params,
                    headers=headers,
                    data=image_data,
                    timeout=60,
                )
                response.raise_for_status()
                result = response.json()

                for detected in result.get("objectsResult", {}).get("values", []):
                    tags = detected.get("tags", [])
                    if tags:
                        objects.append(tags[0].get("name", "Unknown object"))

                message = "Image saved successfully. Vision AI analysis completed."
                if not objects:
                    message = "Image saved successfully. No objects were detected."

            except requests.exceptions.RequestException as exc:
                # The image has already been saved if this happens.
                error = (
                    "Your image was saved in Blob Storage, but Vision AI could not analyse it. "
                    "Check VISION_ENDPOINT, VISION_KEY, region and API access. "
                    f"Details: {exc}"
                )
            except Exception as exc:
                error = f"Could not process the upload: {exc}"

    return render_template(
        "index.html",
        image_url=image_url,
        objects=objects,
        message=message,
        error=error,
    )

@app.errorhandler(413)
def too_large(_error):
    return "Image is too large. Please upload an image smaller than 10 MB.", 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
