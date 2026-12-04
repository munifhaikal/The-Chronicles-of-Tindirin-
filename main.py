import uvicorn

from twenty import settings

if __name__ == "__main__":
    host = settings.optional_setting("API_HOST", "127.0.0.1")
    port = int(settings.optional_setting("API_PORT", "8401"))
    reload = settings.optional_setting("API_RELOAD", "true").lower() not in {
        "0",
        "false",
        "no",
    }
    uvicorn.run("twenty.api:app", host=host, port=port, reload=reload)
