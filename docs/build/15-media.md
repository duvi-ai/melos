# 15 Images and Video

**Goal:** a post can carry up to 20 images or one video, on a folder or on S3.

## Read first

- [Files](/reference/limits#files), [Text that isn't ours](/standards/security#text-that-isn-t-ours)
- Pillow on [formats](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html) and [big images](https://pillow.readthedocs.io/en/stable/reference/Image.html)
- `shared/lib/use-file-drop.ts`

## Build

1. **`clients/storage/`:** `put`, `open`, `delete`, with [one file for each way](/standards/structure#a-client): `folder.py`, which is the default, and `s3.py` if `S3_URL` is set. S3 is a language many services speak, so the address may be any of them.
2. **A volume** for the folder, shared by the backend and the worker, in both compose files.
3. **Migration `0010_media`** and `media/`: upload, read, change the description.
4. **Images** are opened with Pillow, turned the right way up, and written again. That drops everything hidden in them, such as where a photo was taken.
5. **In the editor:** add, drop, paste, move, remove, describe. "Download images" beside "Copy post", because LinkedIn takes them as files.
6. **`media.clean`,** once a day: deletes files no version has used for 7 days.

## Traps

- **Media belong to a version.** Removing an image makes a new version, and Undo brings it back. So never delete a file when it is removed from a post.
- **Read the kind from the bytes.** The name and the `Content-Type` come from the browser.
- **A small file can be a huge image.** Pillow stops at `MAX_IMAGE_PIXELS`. Set it, and turn its warning into an error.
- **Read uploads in pieces** and stop at the limit. `Content-Length` can be missing or wrong.
- **Never load a video into memory.** Stream it in and out.
- **Video needs `Range`,** or Safari doesn't play it. The proxy passes it on already.
- **An image from another organization** in `media_ids` must be refused. Check every id.
- **The path of a file** comes from our own id, never from its name.
- **Pillow and `boto3` block.** `asyncio.to_thread`. `boto3` is the library for S3.
- **The released image runs as user 1001,** and a new volume belongs to root. Make the folder in the Dockerfile with that owner, so the volume takes it over. On your laptop everything runs as root and hides this.
- **`media.clean` looks across organizations,** so its query ends in `_everywhere`.

## Done when

- [ ] 20 images, moved around, one removed, undone, reloaded. Still right.
- [ ] A photo from a phone is the right way up, and `exiftool` finds no place in the saved one.
- [ ] A text file named `photo.png`, an SVG and an 11 MB image are refused with a useful sentence, and nothing is left on disk.
- [ ] A 200 MB video goes up while the backend's memory stays flat. Show `docker stats`.
- [ ] Someone from another organization gets a 404 on the file's address.
- [ ] The same with S3, for example with a MinIO container on your laptop.
