from fastapi import FastAPI, status

app = FastAPI(title="LabElec Backend", version="1.0.0")


# Comprobar salud del servidor
@app.get("/health", status_code=status.HTTP_200_OK)
def check_health_status():
    return {"status": "OK"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", reload=True)