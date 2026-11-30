"""Diagnóstico (não é teste do pytest): o cliente urllib da montagem consegue ler a API do Contratos.gov.br?
Uso, dentro de motor/: python ../tests/diag_contratos_tls.py <rotulo>"""
import json
import ssl
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import gof_capacidade as cap  # noqa: E402

print(sys.argv[1] if len(sys.argv) > 1 else "-", ssl.OPENSSL_VERSION,
      "com set_groups" if hasattr(ssl.SSLContext, "set_groups") else "sem set_groups")
for ug in ("160336", "160285", "160529"):
    t0 = time.time()
    try:
        req = urllib.request.Request(cap.CTR + "/contrato/ug/%s" % ug,
                                     headers={"accept": "application/json", "user-agent": "painel-gof-baaplog"})
        with urllib.request.urlopen(req, timeout=60, context=cap.TLS if sys.argv[1:] == ["corrigido"] else None) as r:
            d = json.loads(r.read().decode("utf-8"))
        print(" ", ug, "ok", len(d), round(time.time() - t0, 1), "s")
    except Exception as e:  # noqa: BLE001
        print(" ", ug, "ERRO", str(e)[:120], round(time.time() - t0, 1), "s")
