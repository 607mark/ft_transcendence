# Avatar Storage (Strategy)

## Approach (MVP)
- Store avatar files on the backend filesystem under a dedicated folder: `media/avatars/`.
- Save the file path (or public URL) in `profiles.avatar_url`.
- Use a default avatar when none is uploaded.

## File Naming
- Use a deterministic but collision-safe name:
  - `avatars/user_<user_id>/<uuid>.png`
- Keep the original extension if it is a supported image type.

## Validation
- Accept only: `png`, `jpg`, `jpeg`, `webp`.
- Max file size: 2 MB (adjustable).
- Validate image dimensions (optional): max 1024x1024.

## Updates and Deletion
- On new upload, replace the previous avatar file for that user.
- If a user deletes their avatar, revert to the default.

## Serving Files
- Development: Django serves uploaded files directly (via `MEDIA_URL` + `MEDIA_ROOT`) so you can see avatars without extra setup.
- Production: Django should not serve media. Nginx serves `/media/` from disk, or a storage service (S3/GCS) serves files by URL.

## Notes
- This is a local-storage MVP. Adaptable to S2/GCS if needed later.
