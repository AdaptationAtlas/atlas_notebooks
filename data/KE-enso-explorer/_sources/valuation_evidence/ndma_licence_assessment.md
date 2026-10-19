# NDMA county bulletins: licence and reuse assessment

Written 2026-10-15. Scope: the values extracted from 810 NDMA county Drought Early Warning (DEW)
bulletins for 2019-2021 (`ndma/ndma_prices_2019_2021.csv` and its summaries), and whether the KE-ENSO
explorer may publish them, and in what form.

**This is not legal advice.** It records what NDMA, Kenyan statute and comparable organisations say
in the copies cached on 2026-10-15, and gives a cautious publication posture based on that record.
No lawyer has reviewed it. Section 5 lists what remains unresolved.

Every source is cached under `cache/lic_*` and listed, with sha256 hashes and access status, in the
source rows built for `sources_licence_rows.csv`. Quotations below were read in those cached copies.

## Summary

- **NDMA publishes no licence, terms of use, disclaimer or open-data statement** for its bulletins.
  None appears on ndma.go.ke, on KnowledgeWeb, or in any of the 810 bulletin PDFs.
- **The only rights statement is a reservation.** Every KnowledgeWeb page, including the county
  bulletin listing and each bulletin's landing page, carries the footer "© 2026. All Rights Reserved.
  National Drought Management Authority." This **corrects** the claim in
  `ndma_bulletin_index.meta.json` (`license` field) and `ndma/README_ndma.md` that KnowledgeWeb shows
  "no copyright notice". The footer exists. It is a generic site footer, but it is a reservation, not a
  grant.
- **Kenyan law gives no open licence for government works.** The Copyright Act protects "reports" and
  "tables and compilations of data". It excludes only written law and judicial decisions, and it vests
  copyright in government works in the Government. The Access to Information Act creates a right of
  *access* to information but says nothing about *reuse*.
- **Kenyan law does allow fair dealing for scientific research, and a right to quote.** Neither the
  NDMA Act nor any page we found restricts reuse. The NDMA Act requires NDMA to "disseminate drought
  management information" and to "publish and publicize" important information.
- **Precedent tolerates derived, attributed reuse.** WFP republishes Kenyan market prices that list NDMA
  as a source under CC BY-IGO on HDX. A 2023 NHESS study with an NDMA staff co-author deposited
  bulletin-derived monthly county impact data under CC BY 4.0. Other studies cite NDMA and point
  readers to KnowledgeWeb instead of redistributing the data.
- **Recommended posture.** Publish derived annual county summary statistics with citation and deep
  links. Do not publish the PDFs or the text snippets. Hold the row-level monthly values until NDMA
  gives written permission. Publish the provenance pointers (doc_uuid and page) so that anyone can
  check the values against NDMA's own copies.

## 1. Does NDMA publish terms, a copyright notice, a disclaimer or a licence?

### ndma.go.ke

- The home page footer (`lic_ndma_home`) reads "2026 • National Drought Management Authority". It
  has no copyright symbol, no rights statement, and no terms, privacy or disclaimer link.
- **Every published page was checked.** The site is WordPress. The REST API list of pages
  (`lic_ndma_wp_pages`) returned 50 pages, and its page 2 returns HTTP 400, so the list is complete.
  - No page is a terms, copyright, disclaimer or licence page.
  - The `cookie-policy` page holds only an unrendered shortcode.
  - The `frequently-asked-questions` page is lorem-ipsum placeholder text.
- The guessed URLs `/terms-and-conditions/`, `/privacy-policy/` and `/disclaimer/` all return 404
  (`lic_ndma_terms`, `lic_ndma_privacy`, `lic_ndma_disclaimer`). `robots.txt` returns HTTP 500
  (`lic_ndma_robots`).
- **The site describes the bulletins as for dissemination.** The `drought-information` page (in
  `lic_ndma_wp_pages`) says NDMA "Publishes monthly drought early warning bulletins to communicate the
  prevailing drought status" and that "The monthly bulletins are disseminated to relevant
  stakeholders, including government agencies, non-governmental organizations, and communities". That
  describes the purpose. It is not a licence.

### knowledgeweb.ndma.go.ke

- The home page, the County Drought Early Warning Bulletins listing (`lic_kw_countybulletins`) and the
  landing page of a sample bulletin (`lic_kw_resourcedetails`, Kajiado August 2021, "Author: NDMA")
  each end with **"© 2026. All Rights Reserved. National Drought Management Authority."**
- There is no terms page. The KnowledgeWeb User Guide (`lic_kw_userguide`) and `/Library/`
  (`lic_kw_library`) return 403. `robots.txt` returns 404 (`lic_kw_robots`).

### The bulletin PDFs

- **All 810 PDFs were scanned, not just 30** (`lic_ndma_pdf_notice_scan`). Every page's text layer was
  searched for copyright, disclaimer, reproduc, permission, all rights, cite, licen, © and "terms of
  use".
- There were 43 matches, and none is a legal notice:
  - 32 are "reproductive" (crop stage, reproductive health).
  - 11 are the verb "cited", as in "drivers cited for" (for example, `1dcb89d8-1784-491f-9ea0-20f9a70d6075` p.5).
- No bulletin carries a copyright line, disclaimer or licence. Logos and other images were not OCRed.
- The bulletins do name NDMA as the issuing body. The sample `149dc2b0-…` p.1 opens "National Drought
  Management Authority KAJIADO COUNTY DROUGHT MONITORING AND EARLY WARNING BULLETIN AUGUST 2021".
- The PDF `author` metadata holds individual staff or "ALRMP" (the predecessor programme), not a
  rights holder.

### Open-data portals

- **Kenya Open Data** (`lic_ke_opendata_home`): opendata.go.ke is now an ArcGIS Hub shell whose
  embedded site configuration reports status 403. There is no CKAN API (`lic_ke_opendata_api`, 404).
  We found no NDMA dataset or licence there.
- **kenya.opendataforafrica.org** returned 403 (`lic_odafrica_kenya`).
- **HDX:** NDMA has no organisation on HDX. Searches for "National Drought Management Authority" and
  "NDMA Kenya" (`lic_hdx_search_ndma`, `lic_hdx_search_ndma_short`) find no dataset published by NDMA.
  The one dataset that names NDMA as a source is WFP's, covered under question 3.
- **No separate NDMA open-data portal** was linked from either site. The ndma.go.ke navigation links
  "Drought information" only to the KnowledgeWeb bulletin lists. "KNADS" did not resolve to any
  identifiable NDMA portal.

### NDMA Act 2016 (No. 4 of 2016; `lic_ke_ndma_act_2016`)

- **s.3(3):** NDMA is "a body corporate with perpetual succession", so it can own property, including
  copyright.
- **s.5(d):** NDMA's functions include to "develop ... an efficient, drought early warning system and
  operate the system".
- **s.5(i):** to "conduct research on drought management and generate, consolidate and disseminate
  drought management information".
- **s.25(1):** "The Board shall publish and publicize all important information within the mandate of
  the Authority that affects the nation."
- **s.25(2):** a citizen's request for information "may be subject to confidentiality requirements of
  the Board".
- **s.6(2)(e):** NDMA may "offer its services to any person upon such terms as the Authority may from
  time to time determine".

**Reading:** the Act requires NDMA to disseminate and publicise, which supports the view that NDMA
intends public use of the bulletins. Nothing in the Act grants third parties a right to republish NDMA
material, and nothing restricts it.

## 2. Kenyan statute: access to information and copyright

### Access to Information Act 2016 (No. 31 of 2016; `lic_ke_ati_act_2016`)

- **s.4(1):** "every citizen has the right of access to information held by— (a) the State".
- **s.4(4):** the Act "shall be interpreted and applied on the basis of a duty to disclose".
- **s.5(1)** requires public entities to publish facts about their organisation, functions, norms,
  decisions and contracts. Under **s.5(1)(c)** they must "publish all relevant facts while formulating
  important policies or announcing the decisions which affect the public".
- **s.5(2):** information "shall be easily accessible and available free or at cost".
- **s.6** allows access to be withheld where disclosure would "substantially prejudice the commercial
  interests, including intellectual property rights, of that entity or third party". So the Act
  assumes public entities can hold intellectual property.
- **Nothing in the Act addresses reuse, redistribution or licensing.** Apart from the Kenya Law site
  footer, the cached text has no occurrence of "re-use", "reuse", "licence", "license" or "open data".
  Access is settled. Reuse is not.

### Copyright Act, Cap. 130 (`lic_ke_copyright_act`)

- **The bulletins are protected works.** Under s.2, "literary work" means "irrespective of literary
  quality" works including "(e) letters, reports and memoranda", "(g) charts and tables" and "(i) tables
  and compilations of data ... but does not include a written law or a judicial decision". The only
  official-text exception is written law and judicial decisions. The bulletins are reports that contain
  tables, so they are eligible works.
- **Originality:** under s.22(3)(a), a work needs "sufficient effort ... to give it an original
  character". The bulletins meet that easily. A single price figure, taken on its own, very likely does
  not.
- **Government works:**
  - **s.25(1)** confers copyright on any eligible work "created pursuant to a commission from the
    Government".
  - **s.31(2)** vests that copyright "initially in the Government ... and not in the author".
  - **s.31(1)(b)** gives the employer copyright in works made in the course of employment, so NDMA, a
    body corporate, owns its staff's work.

  Either way, copyright sits with the State or NDMA. Kenya therefore has a Crown-copyright-like regime,
  not a public-domain rule for government works.
- **Exclusive rights:** s.26(1) gives control of "(a) the reproduction in any material form", and of
  "(d) the communication to the public of the whole work or a substantial part thereof, either in its
  original form or in any form recognizably derived from the original". The phrase "recognizably
  derived" is what makes a complete row-level extraction riskier than a summary statistic.
- **Exceptions:** Second Schedule A.1 excludes from copyright control "(a) ... fair dealing for the
  purposes of scientific research, private use, criticism or review, or the reporting of current
  events" and "(c) right to quote".
- **No database right, no fact exclusion:** the words "database" and "ideas" do not appear in the Act
  text, so there is no separate database right. The Act also has no express exclusion of facts. Whether
  extracting facts (numbers) from protected tables infringes is not settled by the text.

## 3. Precedent

- **WFP on HDX** (`lic_hdx_wfp_kenya_prices`): the "Kenya - Food Prices" dataset is published under
  `license_title` "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)". Its
  `dataset_source` lists "National Drought Management Authority (NDMA)" and "Arid Lands Resource
  Management Project (ALRMP)" among its sources. So a UN agency openly licenses market prices sourced
  in part from NDMA.

  Two caveats:
  - We could not tell which series came from NDMA. The file holds retail food, meat and milk prices,
    not the bulletins' live-animal prices.
  - HDX requires contributors to have onward-sharing rights. Its terms (`lic_hdx_terms`) say
    "Organizations may use HDX to share data from other sources if the applicable license allows for
    onward sharing". WFP may hold a data-sharing arrangement with NDMA that we cannot see.
- **NHESS 2023 and its 4TU data deposit** (`lic_lam2023_nhess`, `lic_lam_odongo_2022_4tu`):
  - Lam et al. (2023), "Linking reported drought impacts with drought indices, water scarcity and
    aridity: the case of Kenya" (doi:10.5194/nhess-23-2915-2023), states: "The monthly county early
    warning bulletins of the National Drought Management Authority (NDMA) of Kenya were used to retrieve
    drought impact data."
  - The companion dataset (doi:10.4121/19620357) is licensed "Creative Commons Attribution 4.0
    International". Its description says: "We have collected monthly county-specific drought impact
    data from county-specific bulletins (County Early Warning Bulletins) of the National Drought
    Management Authority (NDMA) in Kenya", including "milk production".
  - **This is the closest precedent:** monthly, county-level, row-level values extracted from the same
    bulletins and openly licensed.
  - However, one co-author is NDMA staff ("Shamton Waruru ... Department of Early Warning System,
    National Drought Management Authority (NDMA)"), which implies institutional consent that our
    project does not have.
- **IJDRR 2025** (`lic_odongo2025_ijdrr`): Odongo et al. (2025) use NDMA bulletin impact data (p.5).
  For data availability they point to the source, "Impact datasets for Kenya: National drought
  management authority (NDMA - KnowledgeWeb)" (p.19), instead of republishing it. This is the cautious
  pattern.
- **PMC13484248** (`lic_pmc13484248`) cites NDMA metrics in prose only ("(Authority 2022)").
- **FEWS NET** (`lic_fewsnet_fdp_policy`, `lic_fewsnet_data_attribution`) states it "publishes all data
  according to permissions provided by the original source institution". For third-party data it tells
  users to "check the primary source's website, and follow their policies on use and re-distribution of
  data" and, "In the absence of specific guidance from the primary source", to "attribute the primary
  source organization clearly and prominently".
- **FAO** (`lic_fao_terms`) warns that with third-party content "it is your responsibility to determine
  whether permission is needed for that re-use and to obtain permission from the copyright owner.
  Examples of components can include ... tables, figures".
- **ReliefWeb** lists NDMA county DEW bulletins for 2019-2022 (`lic_reliefweb_search`). This shows
  that NDMA bulletins are re-hosted by OCHA, presumably with NDMA's agreement. ReliefWeb's pages, terms
  and API were blocked to us (`lic_reliefweb`), so we have not read its attribution or rights wording.
- IPC terms (`lic_ipc_terms`, 403) and a WFP terms page (`lic_wfp_terms`, 404) could not be read.

**Overall:** international aggregators and researchers reuse NDMA-derived numbers with attribution.
The open licensing of row-level NDMA-derived data that we can see (WFP, the 4TU deposit) comes from
parties with an NDMA relationship, either a source arrangement or an NDMA co-author. The organisations
with explicit policies (FEWS NET, FAO) defer to the primary source's permission when no licence exists.

## 4. Recommended publication posture

| Tier | Content | Recommendation | Basis |
|---|---|---|---|
| A | Annual county x item summary parameters: median, IQR, n months and n bulletins, for 2019-2021 (`ndma_county_price_summary.csv`, after review) | **Publish**, with the citation block below and links to the KnowledgeWeb county bulletin list | These are derived statistics, not a recognisable reproduction of any bulletin. They support the research and cite the source. They match NDMA's dissemination mandate (NDMA Act s.5(i), s.25) and attributed precedent (FEWS NET, WFP). |
| B | Provenance pointers: county, year, month, item, `doc_uuid`, page and a KnowledgeWeb deep link, **without** the value or snippet | **Publish** | This is metadata and links to NDMA's own hosting, the same posture as the existing bulletin index. Anyone can check every summary input against NDMA's copy. |
| C | Row-level monthly values: county x month x item value, `sta_value` | **Hold. Do not publish until NDMA gives written permission.** Share privately with reviewers on request. | It is a complete systematic extraction across 810 bulletins, arguably "a substantial part ... in any form recognizably derived" (s.26(1)(d)). KnowledgeWeb reserves all rights. The one open row-level precedent had an NDMA co-author. The value is in the summaries, and tier B already gives verifiability. |
| D | `raw_text_snippet` column, page images and the PDFs | **Never publish.** Keep local; `.gitignore` already excludes `*.pdf`. | Verbatim text reproduces the literary work directly. NDMA's own pages make the PDFs available, so deep links are enough. |

Notes on the posture:

- **Fair dealing for scientific research covers internal analysis.** Publishing derived parameters in a
  public tool is likely, but not certainly, covered as well. The Act does not define "fair".
- **If NDMA grants permission, move tier C to publish** under whatever licence NDMA names, ideally
  CC BY 4.0. Record the grant (email or letter) in `_sources/valuation_evidence/` and update the
  `license` field.
- **Correct two existing claims.** `ndma_bulletin_index.meta.json` (`license`) and `ndma/README_ndma.md`
  say KnowledgeWeb shows "no copyright notice". Change that to "KnowledgeWeb pages carry a generic
  '© 2026. All Rights Reserved. National Drought Management Authority.' footer; no licence, terms page or
  per-document notice exists." This assessment does not edit those files.

### Attribution and citation block (for the notebook and the data README)

> Livestock, milk and maize prices and household milk production for Kenyan ASAL counties, 2019-2021,
> are summary statistics derived by the KE-ENSO explorer team from the National Drought Management
> Authority (NDMA) county Drought Early Warning Bulletins. Source: National Drought Management Authority
> (NDMA), Kenya. *County Drought Early Warning Bulletins, January 2019 - December 2021* (23 counties,
> 810 bulletins). Nairobi: NDMA. Available from NDMA KnowledgeWeb,
> https://knowledgeweb.ndma.go.ke/Public/Resources/CountyBulletins.aspx?ID=11 (accessed 2026-10-15).
> Individual bulletins: `https://knowledgeweb.ndma.go.ke/Library/doclink.aspx?document=<doc_uuid>`.
> © National Drought Management Authority. The values shown are our extraction and aggregation (medians
> of monthly bulletin values). Any errors are ours, not NDMA's, and NDMA has not reviewed or endorsed
> them. The original bulletins are not redistributed here; please consult NDMA's copies.

Short form for figure captions: "Source: derived from NDMA County Drought Early Warning Bulletins
2019-2021 (knowledgeweb.ndma.go.ke)."

### Draft permission request to NDMA (tightened 2026-10-19)

> **To:** [named NDMA contact, via CGIAR Climate Action Africa introduction]; cc info@ndma.go.ke
> **Subject:** Permission to use NDMA drought bulletin data in a Kenya climate-risk research tool (CGIAR)
>
> Dear [Name],
>
> I lead [role] at the Alliance of Bioversity International and CIAT (CGIAR), where we are building the
> Kenya ENSO Explorer, a research tool within the Africa Agriculture Adaptation Atlas on how El Niño and
> La Niña affect crops and livestock in Kenya's ASAL counties.
>
> NDMA's county Drought Early Warning Bulletins are the best record of local livestock and milk prices. To
> value pastoral herds, we have used the 2019-2021 bulletins from KnowledgeWeb to compute **annual county
> median prices** (cattle, goats, sheep, camels and milk). These summaries appear, with full citation and
> links to the bulletins, in a **beta-testing version** of the tool, which states that we are seeking NDMA's
> permission. We have not published the bulletins, their text or the monthly figures.
>
> We would be grateful for NDMA's permission to:
> 1. **Publish the annual county summaries** in the Explorer and its documentation, attributed to NDMA.
> 2. **Publish the monthly county price series** we compiled from the bulletins, under a licence of NDMA's
>    choosing (we suggest CC BY 4.0), so that seasonal and drought price trends can be shown.
>
> We would also welcome advice on whether NDMA holds these indicators in a structured database or feed,
> and we would be happy to share our compilation with your Early Warning team for checking before release,
> using whatever attribution wording NDMA prefers.
>
> If NDMA prefers that we not use the data, we will remove it from the beta and use other sources.
>
> Thank you for producing and publishing this valuable record.
>
> Kind regards,
> [Name], [Title]
> Alliance of Bioversity International and CIAT, [email, phone]

## 5. Unresolved and caveats

- **No legal review.** Whether extracting numerical values from copyrighted tables infringes under
  Kenyan law (no fact exclusion in the text, s.26(1)(d) "recognizably derived") is an open question
  that only a Kenyan IP lawyer, or NDMA's consent, can settle.
- **Who owns the copyright, Government (s.25) or NDMA as employer (s.31(1)(b)), is unresolved.** It
  matters only for whom to ask. NDMA is the practical addressee in either case.
- **Some sources could not be read:** the KnowledgeWeb User Guide, ReliefWeb's pages and terms, the
  IPC terms and the Kenya Open Data catalogue were blocked or unavailable. Any of them could hold
  relevant wording.
- **The WFP/HDX precedent is indirect.** We could not see what WFP's arrangement with NDMA is, or
  whether the NDMA-sourced series overlap ours.
- **Silence is not consent.** If NDMA does not reply, keep tier C held. Tiers A and B rest on the
  research fair-dealing exception and attribution, not on a licence.
