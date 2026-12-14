"""Launch Bittle Studio with its viewport capture script enabled."""

import sys
from pathlib import Path

import uvicorn
from fastapi import Request
from fastapi.responses import FileResponse, Response


def main(studio_dir: Path) -> None:
    sys.path.insert(0, str(studio_dir.resolve() / "app"))
    import server as studio

    script = Path(__file__).resolve().parent / "server/static/studio-viewport.js"
    studio.AUTOSAVE = True

    # Keep Studio's module URL so its relative imports keep resolving under /web/.
    workbench_js = (studio.ROOT / "web/app.js").read_text(encoding="utf-8")
    render_call = "renderer.render(scene,camera);"
    if workbench_js.count(render_call) != 1:
        raise RuntimeError("Cannot attach Marshall's cameras: Bittle Studio's render loop has changed.")
    workbench_js = 'import { publishMarshallFrame } from "/marshall-viewport.js";\n' + workbench_js.replace(
        render_call,
        render_call + 'publishMarshallFrame(scene, renderer, robotLinks.get("head-link"));',
        1,
    )

    @studio.app.get("/marshall-viewport.js")
    def viewport_script():
        return FileResponse(script, media_type="text/javascript", headers={"Cache-Control": "no-cache"})

    @studio.app.middleware("http")
    async def attach_viewport_capture(request: Request, call_next):
        if (
            request.method != "GET"
            or request.url.path != "/web/app.js"
            or request.url.hostname not in ("127.0.0.1", "localhost")
        ):
            return await call_next(request)
        return Response(workbench_js, media_type="text/javascript", headers={"Cache-Control": "no-cache"})

    uvicorn.run(studio.app, host="127.0.0.1", port=8765, access_log=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
