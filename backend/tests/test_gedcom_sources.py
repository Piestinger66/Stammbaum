"""Quellen und Belege in GEDCOM (Plan 18, Tranche E): Export, Import, Rundreise."""

import io
import time

import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Citation, CitationImage, Person, Source
from stammbaum.db.session import make_engine
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_media import open_import_source
from stammbaum.services.gedcom_read import read_gedcom

OLD = {"birth_date": {"date1": {"year": 1890}}, "deceased": True}


def jpeg() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (600, 400), "white").save(buffer, format="JPEG")
    return buffer.getvalue()


def source(client, title="Taufbuch Ried 1880–1900", **fields):
    return client.post("/api/sources", json={"title": title, **fields}).json()["id"]


def cite(client, **payload):
    response = client.post("/api/citations", json=payload)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def export(client, version="5.5.1", photos=False, anonymize=False):
    response = client.get(
        f"/api/export/gedcom?version={version}&photos={str(photos).lower()}"
        f"&anonymize_living={str(anonymize).lower()}"
    )
    assert response.status_code == 200, response.text
    return response


def block(text: str, start: str) -> list[str]:
    """Zeilen eines Datensatzes ab der Zeile `start` bis zum nächsten Datensatz."""
    lines = text.splitlines()
    i = lines.index(start)
    end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith("0 ")), len(lines))
    return lines[i:end]


@pytest.fixture
def karl(client, make_person):
    """Karl mit Geburt, Beruf und Belegen an Geburt, Name, Beruf und allgemein; Familie mit
    Beleg an der Heirat."""
    pid = make_person("Karl", "Berger", birth_place="Ried", occupation="Bauer", **OLD)
    wife = make_person("Maria", "Huber", **OLD)
    fam = client.post(
        "/api/families",
        json={
            "partner1_id": pid,
            "partner2_id": wife,
            "kind": "marriage",
            "marriage_date": {"date1": {"year": 1914}},
        },
    ).json()["id"]
    tb = source(
        client,
        author="Pfarre Ried",
        repository="Diözesanarchiv Linz",
        call_number="Tb 4",
        url="https://data.matricula-online.eu/ried",
        note="Online einsehbar",
    )
    hs = source(client, "Heimatschein")
    ids = {
        "birth": cite(
            client, source_id=tb, person_id=pid, fact="birth", page="S. 12", note="Pate: Josef"
        ),
        "name": cite(client, source_id=hs, person_id=pid, fact="name"),
        "occupation": cite(
            client, source_id=hs, person_id=pid, fact="occupation", page="Rückseite"
        ),
        "general": cite(client, source_id=hs, person_id=pid, fact="general"),
        "death": cite(client, source_id=hs, person_id=pid, fact="death"),  # nur „verstorben“
        # Maria hat keinen Beruf → Beleg am Datensatz mit eigenem Kennzeichen
        "maria": cite(client, source_id=hs, person_id=wife, fact="occupation"),
        "marriage": cite(client, source_id=tb, family_id=fam, fact="marriage", page="S. 80"),
    }
    return {"id": pid, "wife": wife, "family": fam, "sources": (tb, hs), "citations": ids}


# --- Export ----------------------------------------------------------------------------


def test_export_551_sources_and_citations(client, karl):
    text = export(client).text
    tb, hs = karl["sources"]
    record = block(text, f"0 @S{tb}@ SOUR")
    assert "1 TITL Taufbuch Ried 1880–1900" in record
    assert "1 AUTH Pfarre Ried" in record
    assert any(line.startswith("1 REPO @R") for line in record)
    assert "2 CALN Tb 4" in record
    assert "1 _SB_URL https://data.matricula-online.eu/ried" in record
    assert "1 NOTE Online einsehbar" in record
    repo_ref = next(line for line in record if line.startswith("1 REPO")).split()[2]
    assert block(text, f"0 {repo_ref} REPO")[1] == "1 NAME Diözesanarchiv Linz"

    indi = block(text, f"0 @I{karl['id']}@ INDI")
    birt = indi.index("1 BIRT")
    assert indi[birt + 1 : birt + 6] == [
        "2 DATE 1890",
        "2 PLAC Ried",
        f"2 SOUR @S{tb}@",
        "3 PAGE S. 12",
        "3 NOTE Pate: Josef",
    ]
    name = indi.index("1 NAME Karl /Berger/")
    assert f"2 SOUR @S{hs}@" in indi[name:birt]
    occu = indi.index("1 OCCU Bauer")
    assert indi[occu + 1 : occu + 3] == [f"2 SOUR @S{hs}@", "3 PAGE Rückseite"]
    deat = indi.index("1 DEAT Y")  # „verstorben“ ohne Datum – Beleg hängt trotzdem dort
    assert indi[deat + 1] == f"2 SOUR @S{hs}@"
    general = indi.index(f"1 SOUR @S{hs}@")
    assert not indi[general + 1].startswith("2 _SB_FACT")
    maria = block(text, f"0 @I{karl['wife']}@ INDI")
    occu_fallback = maria.index(f"1 SOUR @S{hs}@")
    assert maria[occu_fallback + 1] == "2 _SB_FACT occupation"

    fam = block(text, f"0 @F{karl['family']}@ FAM")
    marr = fam.index("1 MARR")
    assert fam[marr + 1 : marr + 4] == ["2 DATE 1914", f"2 SOUR @S{tb}@", "3 PAGE S. 80"]


def test_export_7_has_no_url_tag_problems(client, karl):
    text = export(client, "7.0").text
    tb, _ = karl["sources"]
    assert "1 TITL Taufbuch Ried 1880–1900" in block(text, f"0 @S{tb}@ SOUR")


def test_living_person_has_no_citations(client, make_person):
    pid = make_person("Lena", "Berger")  # gilt als lebend
    hs = source(client, "Geburtsurkunde Lena")
    cite(client, source_id=hs, person_id=pid, fact="general", page="geheim")
    text = export(client, anonymize=True).text
    assert "geheim" not in text
    assert "SOUR @S" not in "\n".join(block(text, f"0 @I{pid}@ INDI"))
    # Auch die Quelle selbst fehlt: ihr Titel nennt die lebende Person (Sicherheitsprüfung).
    assert "Geburtsurkunde Lena" not in text


def test_anonymized_export_keeps_sources_of_the_deceased(client, karl, make_person):
    lena = make_person("Lena", "Berger")  # lebend
    secret = source(client, "Tagebuch Lena", repository="Privatarchiv Lena")
    cite(client, source_id=secret, person_id=lena, fact="general")
    unused = source(client, "Unbenutzte Quelle")
    text = export(client, anonymize=True).text
    tb, hs = karl["sources"]
    assert f"0 @S{tb}@ SOUR" in text and f"0 @S{hs}@ SOUR" in text
    assert f"0 @S{secret}@ SOUR" not in text and "Privatarchiv Lena" not in text
    assert f"0 @S{unused}@ SOUR" not in text  # mit Filter nur benötigte Quellen
    # Ohne Filter geht alles mit.
    full = export(client, anonymize=False).text
    assert "Tagebuch Lena" in full and "Unbenutzte Quelle" in full


# --- Rundreise -------------------------------------------------------------------------


def import_into(tmp_path, data: bytes, archive: bool):
    target = tmp_path / "ziel"
    (target / "photos").mkdir(parents=True)
    url = f"sqlite:///{(target / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    path = tmp_path / ("export.zip" if archive else "export.ged")
    path.write_bytes(data)
    session = Session(engine)
    with open_import_source(path, folder=False) as (raw, media):
        report = import_gedcom(session, read_gedcom(raw), media=media, photo_dir=target / "photos")
    session.commit()
    return session, report, target / "photos"


def summary(session: Session):
    sources = {
        s.title: (s.author, s.repository, s.call_number, s.url, s.note)
        for s in session.scalars(select(Source))
    }
    names = {p.id: p.given_names for p in session.scalars(select(Person))}
    citations = sorted(
        (
            names.get(c.person_id, "Familie") if c.person_id else "Familie",
            c.fact,
            c.source.title,
            c.page,
            c.note,
            len(c.images),
        )
        for c in session.scalars(select(Citation))
    )
    return sources, citations


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_round_trip_with_scans(client, karl, tmp_path, version):
    scan = client.post(
        f"/api/citations/{karl['citations']['birth']}/scans",
        content=jpeg(),
        headers={"Content-Type": "image/jpeg"},
    )
    assert scan.status_code == 200
    response = export(client, version, photos=True)

    session, report, photo_dir = import_into(tmp_path, response.content, archive=True)
    sources, citations = summary(session)
    assert sources == {
        "Taufbuch Ried 1880–1900": (
            "Pfarre Ried",
            "Diözesanarchiv Linz",
            "Tb 4",
            "https://data.matricula-online.eu/ried",
            "Online einsehbar",
        ),
        "Heimatschein": (None, None, None, None, None),
    }
    assert citations == [
        ("Familie", "marriage", "Taufbuch Ried 1880–1900", "S. 80", None, 0),
        ("Karl", "birth", "Taufbuch Ried 1880–1900", "S. 12", "Pate: Josef", 1),
        ("Karl", "death", "Heimatschein", None, None, 0),
        ("Karl", "general", "Heimatschein", None, None, 0),
        ("Karl", "name", "Heimatschein", None, None, 0),
        ("Karl", "occupation", "Heimatschein", "Rückseite", None, 0),
        ("Maria", "occupation", "Heimatschein", None, None, 0),
    ]
    image = session.scalars(select(CitationImage)).one()
    assert (photo_dir / image.file).is_file()
    assert report.scans == 1
    # Nichts davon landet zusätzlich als „Quelle: …“ in den Anmerkungen.
    karl_person = session.scalars(select(Person).where(Person.given_names == "Karl")).one()
    assert "Quelle" not in (karl_person.notes or "")
    session.close()


def test_round_trip_without_archive_keeps_citations(client, karl, tmp_path):
    response = export(client, "7.0")
    session, report, _ = import_into(tmp_path, response.content, archive=False)
    _, citations = summary(session)
    assert len(citations) == 7
    assert report.scans == 0
    session.close()


# --- Import fremder Dateien ------------------------------------------------------------


def ged(*lines: str) -> bytes:
    return ("\n".join(["0 HEAD", "1 CHAR UTF-8", *lines, "0 TRLR"]) + "\n").encode()


def run(tmp_path, *lines):
    url = f"sqlite:///{(tmp_path / 'f.db').as_posix()}"
    upgrade_to_head(url)
    session = Session(make_engine(url))
    report = import_gedcom(session, read_gedcom(ged(*lines)))
    session.commit()
    return session, report


def test_import_foreign_sources(tmp_path):
    session, report = run(
        tmp_path,
        "0 @I1@ INDI",
        "1 NAME Anna /Huber/",
        "1 BIRT",
        "2 DATE 1 MAR 1900",
        "2 SOUR @S1@",
        "3 PAGE fol. 7",
        "3 DATA",
        "4 TEXT Anna, Tochter des …",
        "1 OCCU Magd",
        "2 SOUR Dienstbotenbuch",
        "1 SOUR Dienstbotenbuch",
        "1 SOUR @S9@",
        "0 @S1@ SOUR",
        "1 TITL Taufbuch Kirchdorf",
        "1 AUTH Pfarramt",
        "1 REPO @R1@",
        "2 CALN 12/3",
        "1 NOTE Mikrofilm",
        "0 @R1@ REPO",
        "1 NAME Landesarchiv",
        "0 @S2@ SOUR",
        "1 TITL Unbenutzte Quelle",
    )
    sources = {s.title: s for s in session.scalars(select(Source))}
    assert set(sources) == {"Taufbuch Kirchdorf", "Dienstbotenbuch", "Unbenutzte Quelle"}
    tb = sources["Taufbuch Kirchdorf"]
    assert (tb.author, tb.repository, tb.call_number, tb.note) == (
        "Pfarramt",
        "Landesarchiv",
        "12/3",
        "Mikrofilm",
    )
    rows = sorted(
        (c.fact, c.source.title, c.page, c.note) for c in session.scalars(select(Citation))
    )
    assert rows == [
        ("birth", "Taufbuch Kirchdorf", "fol. 7", "Text: Anna, Tochter des …"),
        ("general", "Dienstbotenbuch", None, None),  # gleicher Text → dieselbe Quelle
        ("occupation", "Dienstbotenbuch", None, None),
    ]
    assert any("@S9@" in p for p in report.problems)
    anna = session.scalars(select(Person)).one()
    assert "Quelle" not in (anna.notes or "")


def test_other_events_keep_source_text_in_notes(tmp_path):
    session, _ = run(
        tmp_path,
        "0 @I1@ INDI",
        "1 NAME Anna /Huber/",
        "1 BAPM",
        "2 DATE 2 MAR 1900",
        "2 SOUR @S1@",
        "3 PAGE fol. 7",
        "0 @S1@ SOUR",
        "1 TITL Taufbuch",
    )
    anna = session.scalars(select(Person)).one()
    assert "Quelle: Taufbuch, fol. 7" in anna.notes
    assert session.scalars(select(Citation)).all() == []


def test_long_source_values_are_cut(tmp_path):
    long_title = "T" * 400
    session, _ = run(
        tmp_path,
        "0 @I1@ INDI",
        "1 NAME Anna /Huber/",
        f"1 SOUR {long_title}",
        "2 PAGE " + "P" * 400,
    )
    src = session.scalars(select(Source)).one()
    assert len(src.title) <= 300 and src.note == long_title
    citation = session.scalars(select(Citation)).one()
    assert len(citation.page) <= 300 and "P" * 400 in citation.note


def test_many_sources_import_in_linear_time(tmp_path):
    lines = []
    for i in range(3000):
        lines += [f"0 @I{i}@ INDI", f"1 NAME P{i} /X/", "1 BIRT", "2 SOUR @S1@", f"3 PAGE {i}"]
    lines += [f"0 @S{i}@ SOUR\n1 TITL Quelle {i}" for i in range(1, 3000)]
    start = time.perf_counter()
    session, _ = run(tmp_path, *lines)
    assert time.perf_counter() - start < 20
    assert session.scalar(select(Source).where(Source.title == "Quelle 1")) is not None
    assert len(session.scalars(select(Citation)).all()) == 3000
