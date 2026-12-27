# Upload a local image

Accepted: JPEG, PNG or WebP, at most 10 MiB. Convert HEIC, GIF or larger files to one of these first and leave the original untouched.

1. Read the real file type and the exact size in bytes:

   ```sh
   file --mime-type -b photo.jpg
   wc -c < photo.jpg
   ```

2. Call `create_image_upload` with that content type and size. It returns an upload address, a one-time token and an asset ID.

3. Send the file. The type must match step 2:

   ```sh
   curl --fail-with-body -X POST "$UPLOAD_URL" \
     -H "X-Upload-Token: $UPLOAD_TOKEN" \
     -H "Content-Type: image/jpeg" \
     --data-binary @photo.jpg
   ```

4. When the upload succeeds, pass the asset ID to `generate_video`.

The token works for this one upload and lasts 30 minutes. If it has expired, call `create_image_upload` again. Do not add an API key or any other credential to the upload request.
