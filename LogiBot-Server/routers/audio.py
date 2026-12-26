from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import FileResponse

from core.config import AUDIO_DIR
from core.security import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/audio/{filename}")
def get_audio(filename: str):
    # Prevent path traversal.
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    path = AUDIO_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio file not found.")
    return FileResponse(path, media_type="audio/wav", filename=filename)
