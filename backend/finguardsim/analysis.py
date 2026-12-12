"""Reproducible observations and a deliberately simple local research baseline.

Thresholds below are experimental review criteria, not regulatory thresholds.
Amounts remain Decimal until rendered as strings. No currency conversion occurs.
"""
from __future__ import annotations

from collections import defaultdict
from bisect import bisect_right
from decimal import Decimal
from typing import Any

import networkx as nx

from .models import Case, Claim, DecisionProposal, Evidence, Finding, Policy

TOOL_VERSION = "deterministic-2.0"
RULE_VERSION = "local-rubric-2.0"
ZERO = Decimal("0")


def _period_days(case: Case) -> Decimal:
    # A minimum one-day observation avoids claiming infinite turnover from one row.
    seconds = Decimal(str((case.window_end - case.window_start).total_seconds()))
    return max(Decimal("1"), seconds / Decimal("86400"))


def _subject_flows(case: Case) -> dict[str, dict[str, Any]]:
    currencies: dict[str, dict[str, Any]] = {}
    for tx in case.transactions:
        if case.subject_account_id not in (tx.from_account, tx.to_account):
            continue
        row = currencies.setdefault(tx.currency, {
            "incoming": ZERO, "outgoing": ZERO, "self_transfer": ZERO,
            "incoming_count": 0, "outgoing_count": 0,
            "incoming_counterparties": set(), "outgoing_counterparties": set(),
        })
        if tx.from_account == tx.to_account:
            row["self_transfer"] += tx.amount
        elif tx.to_account == case.subject_account_id:
            row["incoming"] += tx.amount
            row["incoming_count"] += 1
            row["incoming_counterparties"].add(tx.from_account)
        elif tx.from_account == case.subject_account_id:
            row["outgoing"] += tx.amount
            row["outgoing_count"] += 1
            row["outgoing_counterparties"].add(tx.to_account)
    return currencies


def analyze_transactions(case: Case) -> Evidence:
    flows = _subject_flows(case)
    result: dict[str, Any] = {}
    for currency, row in sorted(flows.items()):
        result[currency] = {
            "incoming": str(row["incoming"]), "outgoing": str(row["outgoing"]),
            "net": str(row["incoming"] - row["outgoing"]),
            "self_transfer": str(row["self_transfer"]),
            "pass_through_ratio": (
                str(min(row["outgoing"] / row["incoming"], Decimal("1")))
                if row["incoming"] > ZERO else None
            ),
            "incoming_count": row["incoming_count"],
            "outgoing_count": row["outgoing_count"],
            "incoming_counterparties": sorted(row["incoming_counterparties"]),
            "outgoing_counterparties": sorted(row["outgoing_counterparties"]),
        }
    source_refs = sorted(t.transaction_id for t in case.transactions
                         if case.subject_account_id in (t.from_account, t.to_account))
    repeat_groups=defaultdict(list)
    daily=defaultdict(int)
    incoming_times=defaultdict(list)
    for tx in case.transactions:
        if case.subject_account_id not in (tx.from_account,tx.to_account):continue
        repeat_groups[(tx.currency,tx.amount)].append(tx.transaction_id)
        daily[tx.timestamp.date().isoformat()]+=1
        if tx.to_account==case.subject_account_id and tx.from_account!=tx.to_account:
            incoming_times[tx.currency].append(tx.timestamp.timestamp())
    for times in incoming_times.values():times.sort()
    rapid=[]
    for tx in case.transactions:
        if tx.from_account!=case.subject_account_id or tx.to_account==tx.from_account:continue
        times=incoming_times[tx.currency]
        pos=bisect_right(times,tx.timestamp.timestamp())-1
        if pos>=0 and tx.timestamp.timestamp()-times[pos]<=86400:
            rapid.append(tx.transaction_id)
    return Evidence(
        evidence_id=f"{case.case_id}:transactions", case_id=case.case_id,
        kind="transaction", producer=f"transaction-tool/{TOOL_VERSION}",
        source_refs=source_refs,
        parameters={"subject_account_id": case.subject_account_id,
                    "window_start": case.window_start.isoformat(),
                    "window_end": case.window_end.isoformat(),
                    "currency_conversion": "none", "self_transfers_excluded_from_flow": True,
                    "pass_through_definition": "min(outgoing/incoming,1); not temporal fund tracing"},
        finding={"per_currency": result,
                 "observed_days": str(_period_days(case)),
                 "total_transaction_count": len(case.transactions),
                 "subject_transaction_count": len(source_refs),
                 "daily_subject_transaction_counts":dict(sorted(daily.items())),
                 "repeated_amount_groups":[{"currency":c,"amount":str(a),"transaction_ids":ids} for (c,a),ids in sorted(repeat_groups.items()) if len(ids)>1],
                 "outgoing_with_prior_same_currency_inflow_24h":rapid,
                 "temporal_limitation":"Temporal co-occurrence, not attribution or tracing of the same funds."},
    )


def analyze_kyc(case: Case) -> Evidence:
    account = next(a for a in case.accounts if a.account_id == case.subject_account_id)
    profile = account.profile
    missing = list(case.missing_fields)
    days = _period_days(case)
    finding: dict[str, Any] = {
        "profile_known": profile is not None,
        "occupation": profile.occupation if profile else None,
        "monthly_income": str(profile.monthly_income) if profile and profile.monthly_income is not None else None,
        "income_currency": profile.income_currency if profile else None,
        "profile_source": profile.source if profile else None,
        "simulated_profile": profile.simulated if profile else False,
        "period_days": str(days), "expected_income_for_window": None,
        "observed_incoming": None, "income_ratio": None,
        "material_mismatch": False, "missing_information": missing,
        "comparison_status": "unknown",
        "limitation": "Incoming transfers are turnover, not verified earnings. The ratio is a review indicator only.",
    }
    refs = [case.subject_account_id]
    status = "MISSING"
    if profile is not None and profile.monthly_income is not None and profile.income_currency:
        subject_flows = _subject_flows(case)
        incoming = subject_flows.get(profile.income_currency, {}).get("incoming", ZERO)
        other_currencies = sorted(c for c, flows in subject_flows.items()
                                  if c != profile.income_currency
                                  and (flows["incoming"] > ZERO or flows["outgoing"] > ZERO))
        missing.extend(f"profile.expected_activity.{currency}" for currency in other_currencies)
        # An explicitly declared currency with no subject rows has observed zero,
        # while missing profile/currency remains unknown above.
        expected = profile.monthly_income * days / Decimal("30")
        ratio = incoming / expected if expected > ZERO else None
        finding.update({
            "expected_income_for_window": str(expected),
            "observed_incoming": str(incoming),
            "income_ratio": str(ratio) if ratio is not None else None,
            "material_mismatch": incoming > expected * Decimal("3"),
            "comparison_status": "zero_declared_income" if expected == ZERO else "compared",
        })
        if other_currencies:
            finding["comparison_status"] = "partial_currency"
            finding["uncompared_currencies"] = other_currencies
        refs += sorted(t.transaction_id for t in case.transactions
                       if t.to_account == case.subject_account_id and t.from_account != t.to_account
                       and t.currency == profile.income_currency)
        status = "MISSING" if missing else "OK"
    return Evidence(
        evidence_id=f"{case.case_id}:kyc", case_id=case.case_id, kind="kyc",
        producer=f"kyc-tool/{TOOL_VERSION}", source_refs=refs,
        parameters={"normalization": "monthly_income * max(window_duration_days,1) / 30",
                    "mismatch_ratio_threshold": "3", "threshold_type": "local research rubric",
                    "currency_conversion": "none"}, finding=finding, status=status,
    )


def analyze_graph(case: Case) -> Evidence:
    graph = nx.DiGraph()
    graph.add_nodes_from(sorted(a.account_id for a in case.accounts))
    edge_groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    for tx in sorted(case.transactions, key=lambda t: t.transaction_id):
        graph.add_edge(tx.from_account, tx.to_account)
        key = (tx.from_account, tx.to_account, tx.currency)
        group = edge_groups.setdefault(key, {"amount": ZERO, "transaction_ids": []})
        group["amount"] += tx.amount
        group["transaction_ids"].append(tx.transaction_id)
    subject = case.subject_account_id
    predecessors = sorted(n for n in graph.predecessors(subject) if n != subject)
    successors = sorted(n for n in graph.successors(subject) if n != subject)
    component = next(c for c in nx.strongly_connected_components(graph) if subject in c)
    # SCC membership establishes a directed return path involving the subject.
    # One shortest return path supplies a witness; no exponential all-cycles search.
    subject_cycle = len(component) > 1
    cycle_edges: list[tuple[str, str]] = []
    cycle_nodes: list[str] = []
    if subject_cycle:
        successor = next(n for n in successors if n in component)
        cycle_nodes = [subject] + nx.shortest_path(graph.subgraph(component), successor, subject)
        cycle_edges = list(zip(cycle_nodes, cycle_nodes[1:]))
    cycle_ids = sorted(t.transaction_id for t in case.transactions
                       if (t.from_account, t.to_account) in set(cycle_edges))
    outgoing: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    for tx in case.transactions:
        if tx.from_account == subject and tx.to_account != subject:
            outgoing[tx.currency][tx.to_account] += tx.amount
    concentration: dict[str, Any] = {}
    for currency, counterparties in sorted(outgoing.items()):
        total = sum(counterparties.values(), ZERO)
        largest_id = sorted(counterparties, key=lambda c: (-counterparties[c], c))[0]
        concentration[currency] = {
            "largest_recipient": largest_id,
            "largest_recipient_share": str(counterparties[largest_id] / total),
            "outgoing_total": str(total),
        }
    patterns = []
    if len(predecessors) >= 3:
        patterns.append("fan_in")
    if len(successors) >= 3:
        patterns.append("fan_out")
    if subject_cycle:
        patterns.append("cycle")
    return Evidence(
        evidence_id=f"{case.case_id}:graph", case_id=case.case_id, kind="graph",
        producer=f"networkx-tool/{TOOL_VERSION}",
        source_refs=sorted(t.transaction_id for t in case.transactions),
        parameters={"fan_threshold": 3, "directed": True, "cycle_search": "strongly connected components + shortest return path",
                    "currency_conversion": "none", "limitation": "Topology is not proof of common ownership or fund provenance."},
        finding={
            "node_count": graph.number_of_nodes(), "edge_count": graph.number_of_edges(),
            "fan_in": len(predecessors), "fan_out": len(successors),
            "incoming_accounts": predecessors, "outgoing_accounts": successors,
            "subject_in_cycle": subject_cycle,
            "cycle_accounts": sorted(set(cycle_nodes)),
            "strongly_connected_accounts": sorted(component) if subject_cycle else [],
            "cycle_transaction_ids": cycle_ids, "patterns": patterns,
            "concentration_by_currency": concentration,
            "edges": [{"from_account": a, "to_account": b, "currency": c,
                       "amount": str(v["amount"]), "transaction_ids": v["transaction_ids"]}
                      for (a, b, c), v in sorted(edge_groups.items())],
        },
    )


def _flags(evidence: list[Evidence]) -> tuple[bool, bool, bool, bool]:
    lookup = {e.kind: e.finding for e in evidence if e.status != "ERROR"}
    flows = lookup.get("transaction", {}).get("per_currency", {})
    throughput = any(Decimal(row["pass_through_ratio"] or "0") >= Decimal("0.8")
                     for row in flows.values())
    graph = lookup.get("graph", {})
    graph_signal = bool(graph.get("patterns"))
    compound_graph = graph.get("fan_in", 0) >= 3 and graph.get("fan_out", 0) >= 3
    mismatch = bool(lookup.get("kyc", {}).get("material_mismatch"))
    return throughput, graph_signal, compound_graph, mismatch


def rule_decision(case: Case, evidence: list[Evidence], policies: list[Policy]) -> DecisionProposal:
    """Fixed review rubric independent of the private reference-label file."""
    throughput, graph_signal, compound, mismatch = _flags(evidence)
    missing = list(case.missing_fields)
    available = {e.kind for e in evidence if e.status != "ERROR"}
    for kind in ("transaction", "kyc", "graph"):
        if kind not in available:
            missing.append(f"analysis.{kind}")
    for item in evidence:
        missing.extend(item.finding.get("missing_information", []))
    missing = sorted(set(missing))
    strong = throughput and graph_signal and (compound or mismatch)
    if strong:
        recommendation = "SEND_TO_COMPLIANCE"
        rationale = "Yerel araştırma ölçütüne göre yüksek giriş-çıkış oranı ve birden fazla yapısal/profil göstergesi birlikte ileri insan incelemesini destekliyor. Bu bulgular suçluluk veya fon kaynağı tespiti değildir."
    elif missing:
        recommendation = "FURTHER_REVIEW"
        rationale = "Eksik bağlam veya açıklanması gereken göstergeler nedeniyle ek bilgi gereklidir. Mevcut kanıt kapatma veya güçlü bir ileri inceleme önerisi için yeterli değildir."
    elif graph_signal or mismatch:
        recommendation = "MONITOR"
        rationale = "Tamamlanmış mevcut bağlamda açıklanması gereken tekil göstergeler var; birleşik uyum incelemesi koşulları oluşmadı. Sinyallerin tekrarı için izleme önerilir."
    else:
        recommendation = "CLOSE"
        rationale = "Sağlanan pencere ve profil kapsamında yerel araştırma ölçütlerinin ileri inceleme göstergeleri birlikte oluşmadı; mevcut alarmın kapatılması destekleniyor. Bu öneri kişinin kesin biçimde aklanması anlamına gelmez."
    positive = [e.evidence_id for e in evidence if e.kind != "policy"]
    opposing = []
    if recommendation != "CLOSE" and not mismatch:
        opposing = [e.evidence_id for e in evidence if e.kind == "kyc" and e.status == "OK"]
    positive = [ref for ref in positive if ref not in opposing]
    return DecisionProposal(
        recommendation=recommendation, rationale=rationale,
        supporting_evidence_ids=positive, opposing_evidence_ids=opposing,
        missing_information=missing,
        alternative_explanations=(
            ["Hipotez: belgelenmiş ticari tahsilat ve ödeme faaliyeti benzer akışlar oluşturabilir; doğrulanmış müşteri bilgisi değildir."]
            if graph_signal or mismatch or throughput else []
        ),
        policy_refs=[p.policy_id for p in policies],
        monitoring_signals=(["Ağ örüntüsünün veya profil uyumsuzluğunun tekrarı"] if recommendation == "MONITOR" else []),
        reassessment_condition=("Yeni benzer alarm veya gözlenen akışta değişim" if recommendation == "MONITOR" else None),
    )


def rule_findings(case: Case, evidence: list[Evidence]) -> list[Finding]:
    findings = []
    for item in evidence:
        if item.kind == "transaction":
            rows = item.finding.get("per_currency", {})
            totals = "; ".join(f"{c}: giriş {r['incoming']}, çıkış {r['outgoing']}" for c, r in rows.items())
            summary = f"İnceleme penceresinde {totals or 'özneye ait akış yok'}. Para birimleri ayrı hesaplandı."
            role = "Transaction Analysis"
        elif item.kind == "kyc":
            summary = ("Mevcut profil ile aynı para birimindeki akış karşılaştırıldı; gelir oranı "
                       + str(item.finding.get("income_ratio")) + ". Gelen transferler doğrulanmış gelir değildir.") if item.finding.get("comparison_status") != "unknown" else "Gelir/profil bağlamı eksik; beklenen davranış karşılaştırması bilinmiyor."
            role = "KYC / Customer Profile"
        elif item.kind == "graph":
            summary = (f"{item.finding['fan_in']} farklı gönderici, {item.finding['fan_out']} farklı alıcı; "
                       f"özneyi içeren döngü: {item.finding['subject_in_cycle']}. İlişki ortak mülkiyet kanıtı değildir.")
            role = "Network / Graph Analysis"
        elif item.kind == "history":
            summary = "İnceleme anından önce onaylanmış, aynı açık müşteri kimliğine ait vaka kayıtları getirildi."
            role = "Previous Case Retrieval"
        else:
            summary = "Kontrollü koleksiyondan kaynak bölümü getirildi; kaynak türü ve yargı alanı korunur."
            role = "Regulation / Policy"
        findings.append(Finding(
            role=role, summary=summary, supporting_evidence_ids=[item.evidence_id],
            missing_information=item.finding.get("missing_information", []),
            claims=[Claim(text=summary, evidence_ids=[item.evidence_id], interpretation=False)],
        ))
    return findings
