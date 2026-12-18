# PhotoApp - Azure Blob Storage + Azure AI Vision

This project is for Question 7E:
- Stores each uploaded image in a private Azure Blob Storage container.
- The Flask Web App calls Azure AI Vision directly using the Image Analysis API.
- Shows the uploaded image and detected object names.

## Files
- `app.py` - Flask application
- `requirements.txt` - Python packages
- `templates/index.html` - upload page and results

## Azure Web App settings
Add these four settings under Web App > Settings > Environment variables > App settings:

1. `VISION_ENDPOINT` = endpoint from your Azure AI Vision resource
2. `VISION_KEY` = Key 1 from your Azure AI Vision resource
3. `AZURE_STORAGE_CONNECTION_STRING` = connection string from Storage Account > Security + networking > Access keys
4. `CONTAINER_NAME` = `photos`

Keep the Vision key and Storage connection string private. Do not put them in HTML or upload them to GitHub.

Create a private Blob container named `photos` in your Storage Account before testing. The app also attempts to create it if it is missing.

## Deploy to Azure App Service
1. Upload the contents of this ZIP to a GitHub repository (keep the `templates` folder).
2. In Azure Portal, open your Python Web App > Deployment Center.
3. Connect the GitHub repository and deploy its main branch.
4. In Web App > Settings > Configuration / Environment variables, set the four app settings above.
5. Set the startup command to:
   `gunicorn --bind=0.0.0.0 --timeout 600 app:app`
6. Save settings and restart the Web App.
7. Open the Web App URL and upload a small JPG or PNG image.

## Important
- The sample accepts JPG, JPEG, PNG, BMP, GIF and WEBP files up to 10 MB.
- Images are stored before Vision AI is called. If analysis fails, the stored upload remains in Blob Storage.
- The displayed image link is a temporary read-only link (one hour); the stored blob remains in the private container.
- Azure AI Vision Image Analysis must be available for your Vision resource and subscription. If the API returns an error, check the endpoint, key, resource region, API availability and quota.
