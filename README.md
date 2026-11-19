# Ételrendelő mini app (DevOps beadandó)

Kacskovics Tibor

Egy egyszerű ételrendelő webapp Flaskkal, és hozzá egy GitHub Actions pipeline, ami minden
`main`-re pusholás után teszteli, buildeli és deployolja az appot.

## Mit tud az app

- étlap (7 étel)
- rendelés leadása névvel, címmel, opcionális kuponnal (`DIAK10` – 10%, `ELSO20` – 20%)
- kiszállítás 590 Ft, 6000 Ft felett ingyenes
- rendelés állapota: fogadva → készül → úton → kiszállítva (törölni csak fogadva állapotban lehet)
- hibás adatnál 400-as hiba, tiltott állapotváltásnál 409

Végpontok:

```
GET   /health
GET   /api/menu
POST  /api/quote
POST  /api/orders
GET   /api/orders
GET   /api/orders/<id>
PATCH /api/orders/<id>/status
```

## Eszközök

- Git + GitHub
- GitHub Actions (CI/CD)
- pytest, flake8
- Docker, GitHub Container Registry (GHCR)
- sandbox: GitHub Actions `sandbox` environment (Ubuntu runner Dockerrel)

## Pipeline

`.github/workflows/ci-cd.yml`, három job:

1. **Teszt** – flake8, pytest (27 teszt), lefedettség minimum 80%
2. **Build** – Docker image build, az image-ben benne van a commit SHA verzióként. Elindítom és
   lefuttatom rajta a smoke tesztet, ha jó, feltöltöm a GHCR-be (`:<sha>` és `:latest` tag).
3. **Deploy** – a sandbox környezetben letölti az image-et a GHCR-ből, elindítja, megvárja amíg
   healthy lesz, aztán a `scripts/smoke_test.sh` végigpróbálja az üzleti funkciókat a futó appon.

A jobok egymásra épülnek (`needs`), ha valamelyik elhasal, a többi nem fut le. Pull requestnél csak
a teszt és a build fut, push és deploy nincs.

## Definition of Done

Akkor kész, ha a Deploy job zöld. A smoke teszt ellenőrzi:

- fut az app és a jó verzió (commit SHA) fut
- betölt a főoldal
- lekérhető az étlap
- le lehet adni egy rendelést és jó a végösszeg
- lekérdezhető a rendelés és lehet állapotot váltani
- hibás rendelésre 400-at ad

## Futtatás saját gépen

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
python wsgi.py
```

Utána: http://localhost:8000

Dockerrel:

```
docker compose up --build
```

Utána: http://localhost:8080

## Megjegyzés

A rendelések memóriában vannak, újraindításnál elvesznek, adatbázist nem raktam bele, mert a
feladatban az üzemeltetés a lényeg. A GitHub runner a deploy után megszűnik, de ugyanez az image
bármilyen Docker hoston elindítható a GHCR-ből.
