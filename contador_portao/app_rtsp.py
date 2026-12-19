"""Contador direto no RTSP (alternativa sem Frigate).

Requer: pip install ultralytics opencv-python  (baixa o modelo YOLO na
primeira execucao). A camera vem da variavel de ambiente CAMERA_RTSP_URL
— nunca coloque usuario/senha da camera no codigo.
Uso: CAMERA_RTSP_URL='rtsp://USUARIO:SENHA@192.168.1.50:554/sub' \
     python3 -m contador_portao.app_rtsp --limite 6
"""
from __future__ import annotations

import argparse
import os
import sys

from .contador import ContadorLinha, Deteccao


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limite", type=int, default=6)
    parser.add_argument("--inverter", action="store_true",
                        help="inverte o sentido de entrada")
    parser.add_argument("--modelo", default="yolov8n.pt")
    args = parser.parse_args()

    url = os.environ.get("CAMERA_RTSP_URL")
    if not url:
        print("Defina CAMERA_RTSP_URL com a URL RTSP do substream.",
              file=sys.stderr)
        return 2
    try:
        import cv2
        from ultralytics import YOLO
    except ImportError:
        print("Instale: pip install ultralytics opencv-python", file=sys.stderr)
        return 2

    modelo = YOLO(args.modelo)
    captura = cv2.VideoCapture(url)
    if not captura.isOpened():
        print("Nao abriu o RTSP. Confira IP, porta e substream.",
              file=sys.stderr)
        return 1

    def ao_evento(e):
        print(f"[{e.tipo}] {e.rotulo} — dentro agora: {e.dentro}", flush=True)

    contador = ContadorLinha(limite=args.limite, inverter=args.inverter,
                             ao_evento=ao_evento)
    try:
        while True:
            ok, quadro = captura.read()
            if not ok:
                print("Stream caiu; tentando reconectar...", file=sys.stderr)
                captura.release()
                captura = cv2.VideoCapture(url)
                continue
            altura, largura = quadro.shape[:2]
            resultado = modelo(quadro, classes=[0, 2], verbose=False)[0]
            deteccoes = []
            for caixa in resultado.boxes:
                rotulo = "person" if int(caixa.cls) == 0 else "car"
                x1, y1, x2, y2 = (float(v) for v in caixa.xyxy[0])
                deteccoes.append(Deteccao(
                    rotulo,
                    ((x1 + x2) / 2 / largura, (y1 + y2) / 2 / altura),
                    float(caixa.conf),
                ))
            contador.atualizar(deteccoes)
    except KeyboardInterrupt:
        return 0
    finally:
        captura.release()


if __name__ == "__main__":
    raise SystemExit(main())
