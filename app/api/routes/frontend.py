"""
Frontend routes for serving HTML pages.
"""
import secrets
from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates

from app.core.config import settings

router = APIRouter()
security = HTTPBasic()
templates = Jinja2Templates(directory="app/templates")


def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    """
    Verify HTTP Basic Auth credentials.
    Username is ignored, only password is checked.
    """
    correct_password = settings.ADMIN_PASSWORD
    is_password_correct = secrets.compare_digest(
        credentials.password.encode("utf8"),
        correct_password.encode("utf8")
    )
    
    if not is_password_correct:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    return credentials.username


@router.get("/", response_class=HTMLResponse)
async def home(
    request: Request,
    username: str = Depends(verify_credentials)
):
    """
    Main page - CV evaluation interface with split screen.
    Left: Upload and results
    Right: Live logs
    """
    return templates.TemplateResponse(
        "evaluation.html",
        {"request": request, "username": username}
    )


@router.get("/vector", response_class=HTMLResponse)
async def vector_evaluation_page(
    request: Request,
    username: str = Depends(verify_credentials)
):
    """
    Vector-based CV evaluation page - multi-step flow.
    1. Create/select job requirement
    2. Upload CV
    3. View results (instant with vector similarity)
    """
    return templates.TemplateResponse(
        "evaluation_vector.html",
        {"request": request, "username": username}
    )


@router.get("/docs-page", response_class=HTMLResponse)
async def docs_page(
    request: Request,
    username: str = Depends(verify_credentials)
):
    """
    API documentation page - embeds Swagger UI.
    """
    return templates.TemplateResponse(
        "docs_page.html",
        {"request": request, "username": username}
    )
