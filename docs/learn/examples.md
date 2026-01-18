# Professional Examples

This section showcases how Strux can be used in various professional domains where precision, structure, and machine-readability are paramount.

## 1. Medical Diagnosis Assistance

In healthcare, every assertion must be backed by evidence (citations) and often carries a confidence level. Strux handles this natively.

```strux
@meta patient_id: "PT-78392"
@meta date: "2025-02-14"

# Clinical Assessment: Hypertension {code:"I10" system:"ICD-10"}

## Current Symptoms
- Patient reports persistent headaches. {severity:moderate duration:"2 weeks"}
- BP readings averaging 150/95 mmHg. {source:"home_monitor" conf:0.9}

## Differential Diagnosis
| Condition | Likelihood | Reason |
| Essential Hypertension | High | Family history, high BMI | {cite:1}
| Secondary Hypertension | Low | Normal renal function | {cite:2}

## Recommendations
> Initiate lifestyle modifications immediately. {priority:urgent}
> Consider Ace-Inhibitor therapy if BP remains elevated > 1 month. {action:prescribe evidence_level:"A"}

@tool check_interactions {drug:"Lisinopril" current_meds:["Ibuprofen"]}
Checking for interactions...
@endtool
```

**Why Strux?**
- **Structured Data**: Attributes like `{code:"I10"}` allow downstream systems to automatically tag and index this report.
- **Audit Trail**: Every symptom and diagnosis can be linked to a specific source or reasoning with `{cite:N}`.

---

## 2. Legal Contract Review

Legal documents require precise references to clauses and risk assessment flagging.

```strux
@meta document_type: "NDA"
@meta jurisdiction: "California"

# Contract Review: Wayne Enterprises {id:contract_402}

## Risk Analysis

### Indemnification Clause
The indemnification language is overly broad and one-sided. {risk:high flag:red}
- Clause 4.2 requires indemnification for "any and all claims". {cite:clause_4.2}
- **Recommendation**: Limit to "direct damages" and exclude "incidental/consequential". {action:negotiate}

### Confidentiality Term
- Duration: 5 years. {risk:low standard:true}
- Exclusions: Standard exclusions apply. {risk:low}

@tool case_law_search {query:"indemnification broad California precedents"}
Finding relevant case law...
@endtool
```

**Why Strux?**
- **Risk Parsing**: An automated system can parse lines with `{risk:high}` and trigger a specialized workflow or alert.
- **Reference**: `{cite:clause_N}` attributes connect the summary directly to the original document text.

---

## 3. Cloud Infrastructure Audit

DevOps reports benefit from specific resource identifiers and status codes.

```strux
@def cluster: "us-east-1-prod"

# Infrastructure Audit: {{cluster}} {timestamp:"2025-01-18T12:00:00Z"}

## Resource Usage
| Service | CPU | Memory | Status | {id:metrics}
| API-Gateway | 45% | 2.1GB | Healthy | {region:"us-east-1a"}
| Worker-Node | 88% | 14GB | Warning | {region:"us-east-1b" alert:true}

## Action Item
> Scale up Worker-Node group by 2 units. {type:action automated:true}

@tool aws_cli {command:"aws autoscaling set-desired-capacity --name worker-group --desired-capacity 5"}
Scaling initiation sequence started...
@endtool
```

**Why Strux?**
- **Automation**: The `{alert:true}` and `{automated:true}` attributes can be read by a deployment agent to auto-execute scaling without human intervention.
