from fastapi import FastAPI, File, UploadFile, Query, HTTPException
from PIL import Image
import io
import os
import subprocess
import tempfile
from typing import Optional

app = FastAPI(title="Tesseract OCR Service", version="1.1")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ocr")
def ocr_png(
        file: UploadFile = File(...),
        lang: str = Query("eng", description="Tesseract language, e.g. eng"),
        psm: int = Query(6, ge=0, le=13, description="Page segmentation mode (0..13)"),
        whitelist: Optional[str] = Query(
            None,
            description="Optional whitelist of allowed characters (tessedit_char_whitelist). "
                        "Example: ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        ),
):
    # Basic validation
    if file.content_type not in ("image/png", "application/octet-stream"):
        raise HTTPException(status_code=415, detail="Please upload a PNG image.")

    data = file.file.read()

    # Validate it's an image
    try:
        Image.open(io.BytesIO(data)).verify()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image data.")

    with tempfile.TemporaryDirectory() as td:
        in_path = os.path.join(td, "input.png")
        out_base = os.path.join(td, "out")

        with open(in_path, "wb") as f:
            f.write(data)

        cmd = [
            "tesseract",
            in_path,
            out_base,
            "-l", lang,
            "--psm", str(psm),
        ]

        # Add whitelist if provided
        if whitelist is not None and whitelist != "":
            # Pass it as a single argument to avoid shell-escaping issues (we don't use shell=True).
            cmd += ["-c", f"tessedit_char_whitelist={whitelist}"]

        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode("utf-8", errors="replace")
            raise HTTPException(status_code=400, detail=f"Tesseract failed: {err.strip()}")

        text_path = out_base + ".txt"
        with open(text_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read().rstrip()

        print(f"OCR result: {text}", flush=True)            

    return {"text": text}