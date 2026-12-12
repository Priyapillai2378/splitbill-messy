from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def _handle_not_found(_request: Request, exc: LookupError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


def _handle_bad_request(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


def register_exception_handlers(application: FastAPI) -> None:
    application.add_exception_handler(LookupError, _handle_not_found)
    application.add_exception_handler(ValueError, _handle_bad_request)
