from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.api.persons import to_person_out
from stammbaum.errors import NotFoundError
from stammbaum.schemas import PersonOut, PhotoCrop
from stammbaum.services import photos
from stammbaum.services.persons import get_person

router = APIRouter(prefix="/api/persons", tags=["Fotos"])


async def photo_body(request: Request) -> bytes:
    """Liest das Bild aus dem Request-Body und bricht ab, sobald es zu groß wird.

    Bewusst roher Body statt Formular-Upload: spart die Abhängigkeit python-multipart.
    """
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > photos.MAX_BYTES:
            error = photos.too_large_error()
            raise HTTPException(413, detail={"code": error.code, "message": error.message})
        chunks.append(chunk)
    return b"".join(chunks)


def _photo_dir(request: Request):
    return get_workspace(request).paths.photo_dir


@router.put("/{person_id}/photo")
def upload_photo(
    person_id: int,
    request: Request,
    data: Annotated[bytes, Depends(photo_body)],
    session: SessionDep,
) -> PersonOut:
    person = get_person(session, person_id)
    photos.save_photo(session, person, data, _photo_dir(request))
    return to_person_out(session, person)


@router.get("/{person_id}/photo")
def get_photo(
    person_id: int,
    request: Request,
    session: SessionDep,
    size: photos.PhotoSize = "full",
) -> FileResponse:
    path = photos.photo_file(get_person(session, person_id), _photo_dir(request), size)
    if path is None or not path.is_file():
        raise NotFoundError("Foto der Person", person_id)
    return FileResponse(
        path,
        media_type=photos.media_type(path),
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.put("/{person_id}/photo/crop")
def set_photo_crop(
    person_id: int, crop: PhotoCrop, request: Request, session: SessionDep
) -> PersonOut:
    person = get_person(session, person_id)
    photos.set_crop(session, person, photos.Crop(**crop.model_dump()), _photo_dir(request))
    return to_person_out(session, person)


@router.delete("/{person_id}/photo", status_code=204)
def delete_photo(person_id: int, request: Request, session: SessionDep) -> None:
    photos.delete_photo(session, get_person(session, person_id), _photo_dir(request))
