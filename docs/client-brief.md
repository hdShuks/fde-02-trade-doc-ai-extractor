# Client brief (fictional)

**From:** Head of Trade Finance Operations, Larkspur Bank
**To:** Forward Deployed Engineering
**Subject:** Document checking for letters of credit

Our trade operations team checks about 1,400 documentary credit presentations a month. Each presentation is a letter of credit (LC) plus a commercial invoice, a bill of lading and sometimes a packing list or insurance certificate. Checkers re-key the same 20 to 30 fields into our trade platform and compare them by eye against the LC terms.

A first-time check takes 35 to 50 minutes. Roughly 60% of first presentations worldwide are discrepant, and we often find discrepancies late, which means fees, unhappy clients and occasional disputes that land in Payment Operations as reconciliation breaks.

**What we need in two weeks:**
1. Upload a presentation (LC, invoice, bill of lading) and get the key fields extracted.
2. An automatic first-pass check against the LC terms with a clear list of discrepancies.
3. Every field shows where it came from and how confident the system is, so a checker can confirm quickly.
4. Low-confidence results must go to a human. The system never "approves" a presentation by itself.
5. No customer data may leave our environment without approval, so the tool must run without an external model, and redact account numbers before any model call when one is approved.

**Success:** cut first-pass checking time by half and catch the common discrepancies (amount, dates, ports, beneficiary name, currency) before a human starts.
