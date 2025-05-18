import os
import django
import sys

# Set up Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "main.settings")
django.setup()

from django.test import Client
from django.urls import reverse
from rest_framework import status

# Create a test client
client = Client()

# Test the file-tree endpoint
def test_file_tree_endpoint():
    # Replace with a valid server connection ID and share ID
    server_id = 1
    share_id = 13
    
    # Construct the URL
    url = reverse('samba-share-service-share-file-tree', kwargs={'pk': server_id, 'share_id': share_id})
    print(f"Testing URL: {url}")
    
    # Make the request
    response = client.get(url)
    
    # Print the response
    print(f"Status code: {response.status_code}")
    print(f"Response content: {response.content.decode()}")
    
    # Check if the response is successful
    if response.status_code == status.HTTP_200_OK:
        print("Test passed: The file-tree endpoint is working correctly.")
    else:
        print("Test failed: The file-tree endpoint returned an error.")

if __name__ == "__main__":
    test_file_tree_endpoint()