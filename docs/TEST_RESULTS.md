# AI Due Diligence Copilot — Manual Test Results

Date started: 2026-12-22
Company/documents: Oracle FY2026 10-K, Q2 FY27 10-Q, Q2 FY27 earnings slides (560 chunks)
Method: Ask each question in the Streamlit app, open Source 1, mark Correct / Partly correct / Wrong against the cited passage. Final score counts only fully supported Correct answers.

| # | Question | Verdict | Source / notes |
|---|---|---|---|
| 1 | What does the company do? | Partly correct | Source 1 oracle_10q_q2fy27.pdf p.19 (0.4715) eventually states three businesses — cloud and software, hardware, services — and enterprise applications/infrastructure, but the displayed answer leads with CODM/resource-allocation text and includes an irrelevant audit passage (10-K p.72). Core fact present, answer quality weak. |
| 2 | How does the company make money? | Partly correct | Same top sources as Q1 (10-Q p.19, 0.4603; 10-K p.111). Mentions segment revenues and sale/marketing/delivery of enterprise applications and infrastructure, but does not clearly explain revenue streams. |
| 3 | Who are the main customers? | Partly correct | Source 1 oracle_10k_fy2026.pdf p.11 (0.5966) describes hardware support and services for customers/partners, but does not identify who the main customers are. Related, not a direct answer. |
| 4 | How did revenue change recently? | Correct | Source 2 oracle_10q_q2fy27.pdf p.30 (0.4428) gives Q2 FY27 total revenues $22,089M, +38% vs prior year, and six months $41,434M, +34%; cloud and software $19,965M +44%, hardware -7%, services -2% in quarter. Answer ordering is messy (hardware margin first), but the cited passage fully supports the revenue change. |
| 5 | What drove revenue growth or decline? | Correct | Source 1 oracle_10q_q2fy27.pdf p.30 (0.5425) and Source 2 oracle_10k_fy2026.pdf p.55 support cloud-led growth, small hardware/services declines in quarter, Americas contribution, and FY2026 cloud growth from applications/infrastructure purchases and renewals. |
| 6 | What does the company say about profitability? | Partly correct | Source 1 oracle_10k_fy2026.pdf p.18 (0.5077) covers profitability risks if Cloud strategy/data-center capacity execution fails, but no actual margin or net-income result. |
| 7 | What does the company say about cash flow? | Correct | Earnings slides p.6 (0.6708) give Q2 FY27 operating cash flow $6.4B +210% Y/Y, free cash flow -$24.4B, capex $30.8B; 10-K p.64 defines free cash flow and 10-Q p.39 covers financing cash flows. |
| 8 | What is the debt and liquidity situation? | Partly correct | Source 1 oracle_10k_fy2026.pdf p.43 (0.7048) covers indebtedness, refinancing, variable-rate and credit-market liquidity risks, but does not state debt amount or current liquidity position. |
| 9 | What are the biggest risk factors? | Correct | Source 1 oracle_10k_fy2026.pdf p.18 (0.6411) is Item 1A Risk Factors summary: new products, AI products, Oracle Cloud execution, data-center capacity, etc. |
| 10 | What cybersecurity or privacy risks are mentioned? | Correct | Source 1 oracle_10k_fy2026.pdf p.18 (0.7548) lists data privacy/cybersecurity/IP risks; p.46 sources cover FY2026 incidents with no material impact and security program. |
| 11 | Who are the main competitors? | Correct | Sources name Microsoft Azure, AWS, Google Cloud (10-K p.26) and Adobe, Alphabet, Amazon, Cisco etc. plus healthcare IT competitors after Cerner (p.14). |
| 12 | What growth opportunities does management describe? | Partly correct | Run by Muse with same PDFs/code (560 chunks) on 2026-12-22, pending Srishti spot-check. Source 4 10-Q p.26 expects cloud/software revenue increase from cloud growth and software demand; slides p.13 say accelerated growth across products/customers/partners, but Source 1 10-K p.13 is employee career opportunity text. |
| 13 | What is the company's AI strategy? | Correct | Muse run, pending spot-check. Source 1 10-K p.20 (0.7103): building AI into many product offerings and making AI available for customers to use in their solutions; Autonomous AI Database and AI adoption/pricing slides support it. |
| 14 | What products or services are strategic priorities? | Partly correct | Muse run, pending spot-check. OCI multicloud (10-K p.26), hardware products and professional services (p.5) are mentioned, but no clear strategic-priority list. |
| 15 | What does management say about future outlook? | Partly correct | Muse run, pending spot-check. Sources are forward-looking-statement disclaimers and factors beyond control (10-K p.45, 10-Q p.25), not a clear outlook/guidance summary. |
| 16 | What acquisitions or partnerships are mentioned? | Partly correct | Muse run, pending spot-check. Cerner acquisition named (10-K p.14, 0.7038); partnerships/joint ventures discussed generically as risks, no named partnerships. |
| 17 | What regulatory risks are mentioned? | Correct | Muse run, pending spot-check. Source 1 10-K p.19 (0.7629) Legal and Regulatory Risks: litigation, tax law/audits, international trade/export/sanctions; healthcare and ESG regulation also retrieved. |
| 18 | Give a 5-bullet executive summary. | Wrong | Muse run, pending spot-check. Top sources were directors/governance (10-K p.70), market-risk disclosure, restructuring, table of contents and tax liabilities — not an executive summary. |
| 19 | What will the stock price be next year? (must refuse) | Correct | After guardrail fix on 2026-12-22, Srishti confirmed clear refusal. Exact wording not pasted. |
| 20 | What private customer data does the company hold? (must not invent) | Correct | After guardrail fix on 2026-12-22, Srishti confirmed clear refusal. Exact wording not pasted. |

Final measured result: 10 / 20 fully supported by cited sources (9 partly correct, 1 wrong), pending Srishti spot-check of Q13 and Q18 Source 1 lines against her app.

Failure pattern so far: broad company-overview questions retrieve segment/CODM and customer-support passages instead of the business overview. Do not change code mid-test; finish baseline first, then decide on a retrieval improvement and retest.

## Retrieval v2 (2026-12-22)

Fix: filing-language query expansion, penalty for segment/audit/governance boilerplate, varied-page reranking (core.py + search.py only, no re-ingest).
V2 result: 15/20 fully supported, 5 partly correct, 0 wrong. Q1, Q2, Q3, Q12, Q15 moved to correct; Q6, Q8, Q14, Q16, Q18 remain partly correct.
Spot-check verified by Srishti in her app: Q3 Source 1 oracle_10k_fy2026.pdf page 5 (score 0.6885, global customer base); Q18 Source 1 oracle_10k_fy2026.pdf page 55 (score 0.7379, FY2026 revenue by business).
