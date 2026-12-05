"""
Seed and verify Tax System data across the Alliance Auth 5 -> 6 database upgrade.

Usage (from the repository root, DJANGO_SETTINGS_MODULE must be set):
    python .github/scripts/aa6_migration_check.py seed <snapshot.json>
    python .github/scripts/aa6_migration_check.py verify <snapshot.json>

``seed`` runs under Alliance Auth 5 after ``migrate``: it creates test data and
writes a snapshot of it. ``verify`` runs under Alliance Auth 6 after ``migrate``
and compares the data in the database against that snapshot. Records are keyed
by EVE IDs and natural keys, not by database IDs, because Alliance Auth 6
switches the primary key of EveCharacter, EveCorporationInfo and
EveAllianceInfo to the EVE ID.

Seeded: both owner types (CorporationOwner, AllianceOwner are the models that
reference eveonline) and everything hanging off them: members, tax accounts,
payments, wallet divisions and journal entries, payment and admin history,
filter sets and filters, groups and update status.
Left out: EveEntity (no relation to eveonline), UserSettings and General.
"""

# Standard Library
import json
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal

# The repository root holds the testauth settings package
sys.path.insert(0, os.getcwd())

# Django
import django  # noqa: E402

django.setup()

# Alliance Auth
from allianceauth.eveonline.models import (  # noqa: E402
    EveAllianceInfo,
    EveCharacter,
    EveCorporationInfo,
)
from allianceauth.groupmanagement.models import Group  # noqa: E402

# AA TaxSystem
from taxsystem import models as ts  # noqa: E402

# (corporation_id, corporation_name, alliance_id or None)
CORPORATIONS = [
    (98000001, "Migration Corp One", 99000001),
    (98000002, "Migration Corp Two", None),
]
ALLIANCES = [(99000001, "Migration Alliance One")]
CHARACTER_IDS = [90000001, 90000002]
DATE = datetime(2026, 1, 15, 12, 30, tzinfo=timezone.utc)


def rows(queryset, key, fields) -> dict:
    """Map ``key(obj)`` to ``fields(obj)`` for every object of the queryset."""
    return {str(key(obj)): fields(obj) for obj in queryset}


def date(value):
    return value.isoformat() if value else None


def snapshot() -> dict:
    """Return the app data in the database, keyed by EVE IDs and natural keys."""
    result = {}

    def owner_fields(owner):
        return {
            "name": owner.name,
            "active": owner.active,
            "tax_amount": str(owner.tax_amount),
            "tax_period": owner.tax_period,
            "tax_message": owner.tax_message,
        }

    # The corporation and alliance owner, the models linked to eveonline
    result["corporation_owners"] = rows(
        ts.CorporationOwner.objects.select_related("eve_corporation"),
        lambda o: o.eve_corporation.corporation_id,
        lambda o: {
            **owner_fields(o),
            "corporation_name": o.eve_corporation.corporation_name,
        },
    )
    result["alliance_owners"] = rows(
        ts.AllianceOwner.objects.select_related("eve_alliance", "corporation"),
        lambda o: o.eve_alliance.alliance_id,
        lambda o: {
            **owner_fields(o),
            "alliance_name": o.eve_alliance.alliance_name,
            "corporation_owner_name": o.corporation.name,
        },
    )

    result["members"] = rows(
        ts.Members.objects.select_related("owner__eve_corporation"),
        lambda m: m.character_id,
        lambda m: {
            "name": m.character_name,
            "corporation_id": m.owner.eve_corporation.corporation_id,
            "status": m.status,
            "logon": date(m.logon),
            "notice": m.notice,
        },
    )

    result["wallet_divisions"] = rows(
        ts.CorporationWalletDivision.objects.select_related(
            "corporation__eve_corporation"
        ),
        lambda d: (d.corporation.eve_corporation.corporation_id, d.division_id),
        lambda d: {"name": d.name, "balance": str(d.balance)},
    )
    result["wallet_journal"] = rows(
        ts.CorporationWalletJournalEntry.objects.select_related(
            "division__corporation__eve_corporation"
        ),
        lambda j: (
            j.division.corporation.eve_corporation.corporation_id,
            j.division.division_id,
            j.entry_id,
        ),
        lambda j: {
            "amount": str(j.amount),
            "balance": str(j.balance),
            "ref_type": j.ref_type,
            "description": j.description,
            "date": date(j.date),
            "first_party": j.first_party_id,
            "second_party": j.second_party_id,
        },
    )

    # Tax accounts, payments, history, filters and groups of both owner types
    for kind, owner_key in (
        ("corporation", lambda x: x.owner.eve_corporation.corporation_id),
        ("alliance", lambda x: x.owner.eve_alliance.alliance_id),
    ):
        prefix = kind.capitalize()
        eve = "eve_corporation" if kind == "corporation" else "eve_alliance"
        account_model = getattr(ts, f"{prefix}PaymentAccount")
        payment_model = getattr(ts, f"{prefix}Payments")
        owner_path = f"owner__{eve}"

        result[f"{kind}_accounts"] = rows(
            account_model.objects.select_related(owner_path, "user"),
            lambda a: (owner_key(a), a.user.username),
            lambda a: {
                "name": a.name,
                "status": a.status,
                "deposit": str(a.deposit),
                "last_paid": date(a.last_paid),
                "notice": a.notice,
            },
        )
        result[f"{kind}_payments"] = rows(
            payment_model.objects.select_related(owner_path, "account__user"),
            lambda p: (owner_key(p), p.entry_id),
            lambda p: {
                "name": p.name,
                "account": p.account.user.username,
                "amount": str(p.amount),
                "date": date(p.date),
                "reason": p.reason,
                "request_status": p.request_status,
                "reviser": p.reviser,
                "journal_entry_id": getattr(p.journal, "entry_id", None),
            },
        )
        result[f"{kind}_payment_history"] = rows(
            getattr(ts, f"{prefix}PaymentHistory").objects.select_related(
                f"payment__{owner_path}", "user"
            ),
            lambda h: (owner_key(h.payment), h.payment.entry_id, h.action),
            lambda h: {
                "user": h.user.username,
                "new_status": h.new_status,
                "comment": h.comment,
                "date": date(h.date),
            },
        )
        result[f"{kind}_admin_history"] = rows(
            getattr(ts, f"{prefix}AdminHistory").objects.select_related(
                owner_path, "user"
            ),
            lambda h: (owner_key(h), h.target, h.action),
            lambda h: {"user": h.user.username, "comment": h.comment},
        )
        result[f"{kind}_filter_sets"] = rows(
            getattr(ts, f"{prefix}FilterSet").objects.select_related(owner_path),
            lambda s: (owner_key(s), s.name),
            lambda s: {
                "description": s.description,
                "enabled": s.enabled,
                "filters": sorted(
                    getattr(s, f"ts_{kind}_filters").values_list(
                        "filter_type", "match_type", "value"
                    )
                ),
            },
        )
        result[f"{kind}_groups"] = rows(
            getattr(ts, f"{prefix}Group").objects.select_related(owner_path),
            lambda g: (owner_key(g), g.name),
            lambda g: {"groups": sorted(g.groups.values_list("name", flat=True))},
        )
        result[f"{kind}_update_status"] = rows(
            getattr(ts, f"{prefix}UpdateStatus").objects.select_related(owner_path),
            lambda u: (owner_key(u), u.section),
            lambda u: {"is_success": u.is_success, "error_message": u.error_message},
        )

    # JSON round trip, so tuples and lists compare equal
    return json.loads(json.dumps(result))


def seed(path: str) -> None:
    """Create test data under Alliance Auth 5 and write the snapshot."""
    # Alliance Auth (External Libs)
    from evesde_factory.allianceauth import (
        EveAllianceInfoFactory,
        EveCharacterFactory,
        EveCorporationInfoFactory,
        UserFactory,
    )

    for alliance_id, name in ALLIANCES:
        EveAllianceInfoFactory(alliance_id=alliance_id, alliance_name=name)
    eve_corporations = {}
    for corporation_id, name, alliance_id in CORPORATIONS:
        alliance = (
            EveAllianceInfo.objects.get(alliance_id=alliance_id)
            if alliance_id
            else None
        )
        eve_corporations[corporation_id] = EveCorporationInfoFactory(
            corporation_id=corporation_id,
            corporation_name=name,
            alliance=alliance,
            create_alliance=False,
        )
    for character_id in CHARACTER_IDS:
        EveCharacterFactory(
            character_id=character_id,
            character_name=f"Migration Pilot {character_id}",
            corporation=eve_corporations[CORPORATIONS[0][0]],
        )
    users = [UserFactory(username=f"migration_user_{index}") for index in range(2)]
    groups = [
        Group.objects.create(name=f"Migration Group {index}") for index in range(2)
    ]
    entity = ts.EveEntity.objects.create(
        id=CHARACTER_IDS[0], name="Migration Pilot", category="character"
    )

    # Corporation side: one owner per corporation, the first with all dependents
    owners = []
    for index, (corporation_id, name, _) in enumerate(CORPORATIONS):
        owners.append(
            ts.CorporationOwner.objects.create(
                name=name,
                eve_corporation=eve_corporations[corporation_id],
                active=not index,
                tax_amount=Decimal(1000000 * (index + 1)),
                tax_period=30 + index,
                tax_message=f"Message {index}",
            )
        )
    corp_owner = owners[0]
    for owner in owners:
        for section in ("wallet", "members"):
            ts.CorporationUpdateStatus.objects.create(
                owner=owner, section=section, is_success=True, error_message=""
            )
    for character_id in CHARACTER_IDS:
        ts.Members.objects.create(
            character_id=character_id,
            character_name=f"Migration Pilot {character_id}",
            owner=corp_owner,
            status="active" if character_id == CHARACTER_IDS[0] else "missing",
            logon=DATE,
            notice=f"Notice {character_id}",
        )
    division = ts.CorporationWalletDivision.objects.create(
        corporation=corp_owner,
        division_id=1,
        name="Master Wallet",
        balance=Decimal("5000000.25"),
    )
    journal = ts.CorporationWalletJournalEntry.objects.create(
        division=division,
        entry_id=5000001,
        amount=Decimal("1000000.00"),
        balance=Decimal("6000000.25"),
        ref_type="player_donation",
        description="Migration donation",
        date=DATE,
        first_party=entity,
        second_party=entity,
    )
    corp_account = ts.CorporationPaymentAccount.objects.create(
        owner=corp_owner,
        user=users[0],
        name="Migration Pilot One",
        deposit=Decimal(500000),
        notice="Account notice",
        last_paid=DATE,
    )
    corp_payment = ts.CorporationPayments.objects.create(
        owner=corp_owner,
        account=corp_account,
        journal=journal,
        entry_id=5000001,
        name="Migration Pilot One",
        amount=Decimal(1000000),
        date=DATE,
        reason="Tax",
        request_status="approved",
        reviser="System",
    )
    ts.CorporationPaymentHistory.objects.create(
        payment=corp_payment,
        user=users[0],
        new_status="approved",
        action="Status Changed",
        comment="Approved",
        date=DATE,
    )
    ts.CorporationAdminHistory.objects.create(
        owner=corp_owner,
        user=users[0],
        target="settings",
        action="Changed",
        comment="Tax changed",
        date=DATE,
    )
    filter_set = ts.CorporationFilterSet.objects.create(
        owner=corp_owner,
        name="Migration corp filters",
        description="Filters",
        enabled=True,
    )
    ts.CorporationFilter.objects.create(
        filter_set=filter_set,
        filter_type="reason",
        match_type="contains",
        value="corp tax",
    )
    ts.CorporationGroup.objects.create(
        owner=corp_owner, name="Migration corp group"
    ).groups.set(groups)

    # Alliance side, tied to the first corporation owner
    alliance_owner = ts.AllianceOwner.objects.create(
        name="Migration Alliance One",
        eve_alliance=EveAllianceInfo.objects.get(alliance_id=ALLIANCES[0][0]),
        corporation=corp_owner,
        tax_amount=Decimal(2000000),
        tax_period=14,
        tax_message="Alliance message",
    )
    ts.AllianceUpdateStatus.objects.create(
        owner=alliance_owner,
        section="payments",
        is_success=False,
        error_message="Seeded error",
    )
    alliance_account = ts.AlliancePaymentAccount.objects.create(
        owner=alliance_owner,
        user=users[1],
        name="Migration Pilot Two",
        deposit=Decimal(-250000),
        last_paid=DATE,
    )
    alliance_payment = ts.AlliancePayments.objects.create(
        owner=alliance_owner,
        account=alliance_account,
        journal=journal,
        entry_id=6000001,
        name="Migration Pilot Two",
        amount=Decimal(2000000),
        date=DATE,
        reason="Alliance tax",
        request_status="pending",
    )
    ts.AlliancePaymentHistory.objects.create(
        payment=alliance_payment,
        user=users[1],
        new_status="pending",
        action="Payment Added",
        comment="Added",
        date=DATE,
    )
    ts.AllianceAdminHistory.objects.create(
        owner=alliance_owner,
        user=users[1],
        target="settings",
        action="Added",
        comment="Alliance added",
        date=DATE,
    )
    alliance_set = ts.AllianceFilterSet.objects.create(
        owner=alliance_owner, name="Migration alliance filters", enabled=False
    )
    ts.AllianceFilter.objects.create(
        filter_set=alliance_set,
        filter_type="amount",
        match_type="exact",
        value="2000000",
    )
    ts.AllianceGroup.objects.create(
        owner=alliance_owner, name="Migration alliance group"
    ).groups.set(groups[:1])

    data = snapshot()
    empty = [name for name, entries in data.items() if not entries]
    if empty:
        sys.exit(f"Seed failed, no data for: {', '.join(empty)}")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    print(f"Seeded {len(data)} model groups, snapshot written to {path}")


def verify(path: str) -> None:
    """Compare the data under Alliance Auth 6 with the snapshot."""
    with open(path, encoding="utf-8") as file:
        expected = json.load(file)
    actual = snapshot()
    if actual != expected:
        for name in expected:
            if actual.get(name) != expected[name]:
                print(f"{name} expected:", json.dumps(expected[name], indent=2))
                print(f"{name} actual:", json.dumps(actual.get(name), indent=2))
        sys.exit("Data changed during the Alliance Auth 6 migration")

    # Alliance Auth 6 uses the EVE ID as primary key of the eveonline models
    for model, id_field, ids in (
        (EveCharacter, "character_id", CHARACTER_IDS),
        (EveCorporationInfo, "corporation_id", [c[0] for c in CORPORATIONS]),
        (EveAllianceInfo, "alliance_id", [a[0] for a in ALLIANCES]),
    ):
        for eve_id in ids:
            obj = model.objects.get(**{id_field: eve_id})
            if obj.pk != eve_id:
                sys.exit(
                    f"{model.__name__} {eve_id} has pk {obj.pk}, expected the EVE ID"
                )
    print(f"Verified {len(actual)} model groups, all data preserved")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("seed", "verify"):
        sys.exit(__doc__)
    {"seed": seed, "verify": verify}[sys.argv[1]](sys.argv[2])
