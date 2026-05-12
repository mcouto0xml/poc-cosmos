from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

app = FastAPI()


@app.post("/action")
async def create_action():
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "message": "Created successfully",
            "chosen_name": "Wall"
        }
    )


@app.get("/healthz")
async def healthz():
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "ok"
        }
    )