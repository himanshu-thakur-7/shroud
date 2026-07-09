"""Example: FastAPI middleware that scrubs request bodies before your logger sees them.

Sits before the built-in access log so the query params and JSON body are
already redacted when uvicorn writes its access line.
"""

import os
from typing import Callable

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

from shroud import Client


class ShroudRequestScrubber(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, *, client: Client) -> None:
        super().__init__(app)
        self._client = client

    async def dispatch(self, request: Request, call_next: Callable):
        body = await request.body()
        if body:
            try:
                text = body.decode("utf-8")
                clean = self._client.redact(text)
                # stash the redacted body on the request scope for the logger
                request.scope["shroud_body"] = clean
            except Exception:
                request.scope["shroud_body"] = "[unredactable body]"
        return await call_next(request)


app = FastAPI()

# Wire the client from env
_shroud = Client(api_key=os.environ["SHROUD_API_KEY"])
app.add_middleware(ShroudRequestScrubber, client=_shroud)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
