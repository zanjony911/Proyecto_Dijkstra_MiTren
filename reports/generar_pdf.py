"""Convierte reports/informe_final.html en reports/informe_final.pdf.

Uso (desde la raíz del proyecto):
    python reports/generar_pdf.py

Requiere Google Chrome o Microsoft Edge instalado. Si además están instalados
``pypdf`` y ``reportlab`` (pip install pypdf reportlab), agrega números de
página. Alternativa manual: abrir el HTML en Chrome → Imprimir → Guardar como
PDF, con "Márgenes: predeterminados" y "Gráficos de fondo" activado.
"""
import shutil
import subprocess
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
HTML = CARPETA / "informe_final.html"
PDF = CARPETA / "informe_final.pdf"

CANDIDATOS = [
    "google-chrome", "chromium", "chromium-browser", "chrome", "msedge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def buscar_navegador():
    for c in CANDIDATOS:
        ruta = shutil.which(c) or (c if Path(c).exists() else None)
        if ruta:
            return ruta
    return None


def numerar_paginas(pdf: Path, titulo: str = "Rutas óptimas en Mi Tren con Dijkstra") -> None:
    try:
        from io import BytesIO
        from pypdf import PdfReader, PdfWriter
        from reportlab.pdfgen import canvas
    except ImportError:
        print("(Sin pypdf/reportlab: el PDF queda sin números de página)")
        return
    lector = PdfReader(str(pdf))
    escritor = PdfWriter()
    total = len(lector.pages)
    for i, pagina in enumerate(lector.pages, start=1):
        if i > 1:                                    # la portada no lleva número
            ancho, alto = float(pagina.mediabox.width), float(pagina.mediabox.height)
            buffer = BytesIO()
            c = canvas.Canvas(buffer, pagesize=(ancho, alto))
            c.setFont("Helvetica", 7.5)
            c.setFillColorRGB(0.36, 0.39, 0.46)
            c.drawString(54, 26, titulo)
            c.drawRightString(ancho - 54, 26, f"{i} / {total}")
            c.setStrokeColorRGB(0.89, 0.91, 0.93)
            c.line(54, 36, ancho - 54, 36)
            c.save()
            buffer.seek(0)
            pagina.merge_page(PdfReader(buffer).pages[0])
        escritor.add_page(pagina)
    with pdf.open("wb") as f:
        escritor.write(f)


def main() -> int:
    navegador = buscar_navegador()
    if not navegador:
        print("No encontré Chrome/Edge. Abre informe_final.html en el navegador e imprímelo como PDF.")
        return 1
    subprocess.run([navegador, "--headless", "--disable-gpu", "--no-sandbox",
                    "--no-pdf-header-footer", f"--print-to-pdf={PDF}", HTML.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    numerar_paginas(PDF)
    print("PDF generado:", PDF)
    return 0


if __name__ == "__main__":
    sys.exit(main())
