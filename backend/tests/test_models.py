import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import FlushError

from stammbaum.db.models import Base, Family, FamilyChild, Person
from stammbaum.db.session import make_engine
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate


@pytest.fixture
def db(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_fuzzy_date_roundtrip(db):
    birth = FuzzyDate(qualifier="about", date1=PartialDate(year=1890))
    db.add(Person(given_names="Johann", surname="Berger", birth_date=birth))
    db.commit()
    db.expire_all()
    person = db.scalars(select(Person)).one()
    assert person.birth_date == birth
    assert person.death_date is None
    assert person.sex == "U"


def test_child_cannot_be_linked_twice(db):
    child = Person(given_names="Karl")
    family = Family()
    db.add_all([child, family])
    db.flush()
    db.add_all(
        [
            FamilyChild(family_id=family.id, child_id=child.id),
            FamilyChild(family_id=family.id, child_id=child.id),
        ]
    )
    # Je nach Situation meldet SQLAlchemy den Konflikt selbst (FlushError)
    # oder die Datenbank (IntegrityError) – beides heißt: abgelehnt.
    with pytest.raises((IntegrityError, FlushError)):
        db.flush()


def test_deleting_person_clears_partner_and_child_links(db):
    father = Person(given_names="Johann")
    child = Person(given_names="Karl")
    db.add_all([father, child])
    db.flush()
    family = Family(partner1_id=father.id, children=[FamilyChild(child_id=child.id)])
    db.add(family)
    db.commit()

    db.delete(father)
    db.delete(child)
    db.commit()

    family = db.scalars(select(Family)).one()
    assert family.partner1_id is None
    assert family.children == []


def test_view_positions_are_removed_with_person_and_view(db):
    from stammbaum.db.models import View, ViewPosition

    karl, lena = Person(given_names="Karl"), Person(given_names="Lena")
    view = View(name="Ganzer Baum", style="classic", collapse={}, sort=0)
    db.add_all([karl, lena, view])
    db.flush()
    db.add_all(
        [
            ViewPosition(view_id=view.id, person_id=karl.id, x=10, y=20, generation=0),
            ViewPosition(view_id=view.id, person_id=lena.id, x=30, y=40, generation=1),
        ]
    )
    db.commit()

    db.delete(karl)
    db.commit()
    assert [p.person_id for p in db.scalars(select(ViewPosition))] == [lena.id]

    db.delete(view)
    db.commit()
    assert db.scalars(select(ViewPosition)).all() == []
