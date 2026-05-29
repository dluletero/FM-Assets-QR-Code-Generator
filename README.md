# FM-Assets-QR-Code-Generator
This is a tested script used to help Facility Administrators or Manager to generate QR codes for asset tagging in large scale facilities which use FM systems that don not have inbuilt Asset QR code generators.

Note: 
1. This script is run in the console or power shell
2. The neccesary modules must be imported for a perfect run e.g, os, pandas, requests, image, reportlabs, etc as seen in the script.
3. This scripts relies on data stored in an excel or .xlsx file
4. Ensure that the .xlsx file columns are named exactly as the fields in the script
5. This script runs on assumption that the qr_link column is externally generated.

Future Design.
The qr-link column will be automatically generated in the script to avoid fetching the link from excel or any external sources.
