"""Realistic seed deals. Each interaction is retained into the deal's memory bank."""
DEALS = [
    {
        "id": "acme-retail", "company": "Acme Retail Group", "contact": "Priya Sharma",
        "role": "VP Operations", "value": 42000, "stage": "Evaluation", "close": "Q3",
        "interactions": [
            ("Discovery call", "12 Nov — Discovery call",
             "Priya Sharma, VP Operations at Acme Retail Group, said store teams lose 6 hours a week re-reading CRM notes before supplier calls. "
             "She objected that our quoted price is too high compared to incumbent LegacySuite. "
             "Their current budget ceiling is 42000 dollars for this year. Competitor LegacySuite was mentioned twice as the incumbent."),
            ("Stakeholder call", "19 Nov — Stakeholder call",
             "CFO Marc Delacroix must approve any spend above 30000 dollars. "
             "IT lead Tom Becker raised a security concern: the tool must pass a SOC2 review before any pilot. "
             "Priya prefers a pilot with two stores before a chain-wide rollout."),
            ("Email thread", "3 Dec — Email thread",
             "Priya replied that LegacySuite renewed at a discount, so pricing is the main blocker. "
             "Tom Becker confirmed the SOC2 questionnaire was sent to our compliance team. "
             "Next step agreed: a 30-day pilot proposal for two stores by 15 Dec."),
        ],
    },
    {
        "id": "northwind-logistics", "company": "Northwind Logistics", "contact": "Daniel Okafor",
        "role": "Head of Supply Chain", "value": 68000, "stage": "Discovery", "close": "Q4",
        "interactions": [
            ("Discovery call", "20 Nov — Discovery call",
             "Daniel Okafor, Head of Supply Chain, worries about SAP integration effort for Northwind Logistics. "
             "He objected that onboarding would slow peak-season operations in December. "
             "Budget discussed was 68000 dollars contingent on integration timeline."),
            ("Follow-up call", "8 Dec — Follow-up call",
             "Their IT partner HexaWorks quoted 3 weeks for the SAP integration. "
             "Daniel asked for two customer references from logistics companies. "
             "The champion is Daniel; finance sign-off sits with CFO Ana Ruiz."),
        ],
    },
    {
        "id": "finedge-insurance", "company": "FinEdge Insurance", "contact": "Sara Lindqvist",
        "role": "Claims Director", "value": 95000, "stage": "Proposal sent", "close": "Q2",
        "interactions": [
            ("Workshop", "25 Nov — Workshop",
             "Sara Lindqvist, Claims Director at FinEdge Insurance, said adjusters forget prior exceptions when handling repeat claims for the same policyholder. "
             "She objected to per-seat pricing and prefers usage-based billing. "
             "Compliance officer Yusuf Ali must review data retention rules before contract signature."),
            ("Proposal review", "10 Dec — Proposal review",
             "Legal asked for a data-processing addendum. Sara confirmed budget approval from the COO pending legal review. "
             "Competitor ClaimCore was shortlisted alongside us, price difference under 10 percent."),
        ],
    },
]
