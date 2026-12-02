"""Diagnóstico (não é teste do pytest): o cliente urllib da montagem consegue ler a API do Contratos.gov.br?
Uso, dentro de motor/: python ../tests/diag_contratos_tls.py <rotulo>
Com o rótulo «corrigido» usa o contexto TLS de gof_http.py e sai com erro se alguma UG 160 do config falhar.
UG lidas do config da OM (config/om.json ou GOF_CONFIG): nada da OM fixo aqui (sincronização inicial, 02/12/2026)."""
import json
import ssl
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import gof_config as cfg  # noqa: E402
import gof_http as cap  # noqa: E402

rotulo = sys.argv[1] if len(sys.argv) > 1 else "-"
print(rotulo, ssl.OPENSSL_VERSION, "com set_groups" if hasattr(ssl.SSLContext, "set_groups") else "sem set_groups")
falhas = 0
for ug in [o["ug160"] for o in cfg.omds()]:
    t0 = time.time()
    try:
        req = urllib.request.Request(cap.CTR + "/contrato/ug/%s" % ug,
                                     headers={"accept": "application/json", "user-agent": "painel-gof"})
        with urllib.request.urlopen(req, timeout=60, context=cap.TLS if rotulo == "corrigido" else None) as r:
            d = json.loads(r.read().decode("utf-8"))
        print(" ", ug, "ok", len(d), "contrato(s)", round(time.time() - t0, 1), "s")
    except Exception as e:  # noqa: BLE001
        falhas += 1
        print(" ", ug, "ERRO", str(e)[:120], round(time.time() - t0, 1), "s")
if rotulo == "corrigido" and falhas:
    sys.exit("corrigido: %d UG sem leitura" % falhas)
