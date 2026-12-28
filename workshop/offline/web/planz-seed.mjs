export default {
  "schema": "planz.workshop-seed/v1",
  "id": "JUBILEE-PINCER-001",
  "title": "Jubilee \u00b7 Two roots",
  "purpose": "One small independently stewarded growing place in a northern region and one in a southern region. Share what works, not assumed rights.",
  "authority": "NONE",
  "goals": [
    {
      "id": "MN",
      "title": "North garden \u00b7 first seed place ready for review",
      "facts": [
        "MN_READY"
      ]
    },
    {
      "id": "NM",
      "title": "South garden \u00b7 first restoration project ready for review",
      "facts": [
        "NM_READY"
      ]
    },
    {
      "id": "BOTH",
      "title": "Both roots ready for review",
      "facts": [
        "MN_READY",
        "NM_READY"
      ]
    }
  ],
  "tasks": [
    {
      "id": "MN_CONTACT",
      "title": "Choose a willing local host",
      "pre": [],
      "add": [
        "MN_HOST"
      ],
      "route": "desk",
      "done": "Record a real host response and scope of interest; a refusal is a hold, not a completed consent gate.",
      "query": "Prepare one unsent invitation for a seed-and-skill exchange",
      "region": "MN",
      "cost": 1,
      "due": "",
      "source": "https://github.com/the-static-collective/planZ/blob/e57b227242d64d4e485540f6406ec63d21407e3c/plans/2026-10-21-common-table-waseca-grand-plan-001.md"
    },
    {
      "id": "MN_FARM",
      "title": "Check Farmamerica plot availability",
      "pre": [
        "MN_HOST"
      ],
      "add": [
        "MN_SITE"
      ],
      "route": "ground",
      "done": "Site use permission, actual water/tools, maintenance and cost confirmed.",
      "query": "North garden garden plot, water and tools",
      "region": "MN",
      "cost": 1,
      "due": "",
      "source": "https://www.farmamerica.org/get-involved"
    },
    {
      "id": "MN_BOX",
      "title": "Check community garden-kit route",
      "pre": [
        "MN_HOST"
      ],
      "add": [
        "MN_SITE"
      ],
      "route": "ground",
      "done": "Eligible willing organization, approved accessible site, water and caretaker confirmed. Verify funding dates; no application assumed.",
      "query": "Garden-in-a-Box site and resources",
      "region": "MN",
      "cost": 2,
      "due": "2027-01-13",
      "source": "https://northerngardener.org/what-we-do/garden-in-a-box/"
    },
    {
      "id": "MN_SUPPLY",
      "title": "Inventory soil, seeds and skills",
      "pre": [
        "MN_SITE"
      ],
      "add": [
        "MN_INPUTS"
      ],
      "route": "research",
      "done": "Record locally suitable materials and real quotes or offers, who can help, and what is still missing.",
      "query": "Jubilee garden seed exchange practical skills",
      "region": "MN",
      "cost": 1,
      "due": "",
      "source": "https://www.wasecaswcd.org/"
    },
    {
      "id": "MN_PLAN",
      "title": "Prepare one bounded garden and exchange plan",
      "pre": [
        "MN_INPUTS"
      ],
      "add": [
        "MN_READY"
      ],
      "route": "habit",
      "done": "Write chosen patch, responsible caretaker, review requirements, budget and one maintenance or return loop. No work is authorized by this record.",
      "query": "One small North garden garden plan",
      "region": "MN",
      "cost": 1,
      "due": "",
      "source": ""
    },
    {
      "id": "NM_PERMISSION",
      "title": "Confirm parcel authority and safe access",
      "pre": [],
      "add": [
        "NM_PERMISSION"
      ],
      "route": "desk",
      "done": "Record actual lawful authority, boundaries and access confirmation; no private parcel identifiers in public records.",
      "query": "Prepare a private land documentation checklist",
      "region": "NM",
      "cost": 1,
      "due": "",
      "source": ""
    },
    {
      "id": "NM_STEWARD",
      "title": "Find a willing locally eligible steward",
      "pre": [
        "NM_PERMISSION"
      ],
      "add": [
        "NM_STEWARD"
      ],
      "route": "desk",
      "done": "Record actual local manager interest, role and consent; no assumed manager or proxy arrangement.",
      "query": "Draft an unsent local conservation partnership inquiry",
      "region": "NM",
      "cost": 1,
      "due": "",
      "source": "https://landlinknm.org/"
    },
    {
      "id": "NM_SEED",
      "title": "Review native seed and site conditions",
      "pre": [
        "NM_STEWARD"
      ],
      "add": [
        "NM_DESIGN"
      ],
      "route": "ground",
      "done": "Document locally qualified site assessment and native seed suitability, including water and permissions.",
      "query": "Native seed stewardship and soil restoration routes",
      "region": "NM",
      "cost": 1,
      "due": "",
      "source": "https://www.socorroswcd.org/about-4"
    },
    {
      "id": "NM_SOIL",
      "title": "Check Healthy Soil route",
      "pre": [
        "NM_STEWARD"
      ],
      "add": [
        "NM_FUNDING"
      ],
      "route": "research",
      "done": "Confirm local manager eligibility, conservation planner, fit, funds and deadlines. Record actual options; not an application or award.",
      "query": "Healthy Soil restoration planning",
      "region": "NM",
      "cost": 2,
      "due": "2027-02-19",
      "source": "https://nmdeptag.nmsu.edu/hsp/requirements-for-individual-applicants.html"
    },
    {
      "id": "NM_PLAN",
      "title": "Prepare one bounded restoration plan",
      "pre": [
        "NM_DESIGN",
        "NM_FUNDING"
      ],
      "add": [
        "NM_READY"
      ],
      "route": "habit",
      "done": "Write site-approved experiment, outcomes to measure, caretaker and maintenance; hold work for separate permission and any grant approval.",
      "query": "One small South garden restoration plan",
      "region": "NM",
      "cost": 1,
      "due": "",
      "source": ""
    }
  ]
};
