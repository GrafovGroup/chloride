# Deletion decision for the site owner

**The discovered public frontend is recoverable. Keep the original hosting and private systems until their data and business workflows have been independently recovered or deliberately retired.** Preserving the site and deleting its production environment are separate decisions. No live update, submission, DNS change or deletion was part of this capture.

## What can be reconstructed

The bilingual pages, route pairs, old URLs, navigation and controls, published business copy and schema, design, images, fonts and responsive layouts are available locally. The [editable project](../project/README.md) builds without a framework deployment or remote asset servers. The [evidence](VERIFICATION.md) records the comparisons. [Inventory](CAPTURE.md), [search and migration audit](content/SEO-AEO.md) and [form contracts](../project/FORMS.md) identify how the public website fits together.

Original site HTML, client bundles, public React data and downloaded media give a record of the published result. The independent source is a reconstruction. Deleting the old installation may permanently remove the maintainable Next.js source, build history, original design and media masters, unpublished pages, environmental settings, server code, secrets, deployment automation, logs and data absent from public responses.

## Business continuity checklist

| Hold point | Evidence to obtain before retirement |
| --- | --- |
| Custody | Verify the actual remote clone and the private ZIP on independent storage. Confirm an owner-controlled copy of the original application repository, hosting export, assets and build configuration where available. Keep encryption keys and credentials in secure custody outside public Git. |
| Historical records | Export databases, CMS and draft content, customer inquiries, past quotes, attachments, CRM records, consent and suppression records, delivery logs, redirects, server logs and analytics. Open a sample from each backup and test database restoration if applicable. Public access cannot establish whether these holdings exist. |
| Quotes and contacts | The preview simulates delivery. Restore or build the shared POST handler, confirm the real receiving queue and senders, and verify a controlled end-to-end staging delivery from all four forms. Check rejection, duplicate handling, abuse protection, retries, notifications and logging. Use approved test recipients. |
| Email and phone | Keep domain renewal, DNS, mail subscriptions, routing and telephone service active. Confirm both public sales addresses and bilingual support. Check the local-only notes before changing providers. DNS alone does not identify the form recipient. |
| Marketing and privacy | Obtain the original tracking and experiment account exports, active page variants, analytics, campaign settings and search account reports. Review consent and masking requirements before enabling replacement analytics. The offline preview omits tracking and experimentation. |
| Sales materials | Locate actual price lists, safety data sheets, specifications, certificates, inventory, logistics and fulfillment documents separately. None were available as downloadable public business documents. Confirm translated product terms, delivery commitments and conflicting technical claims with the owner. |
| Search and routing | Review the 12 FAQ labels pointing at Contact, footer language jumps, 404 probes and bilingual inconsistencies in the [audit](content/SEO-AEO.md). Merge known historical inbound URLs and redirects from logs and search accounts with the [migration table](content/migration.csv). Retain successful routes, campaign parameters, product choices and genuine 404s. |
| Cutover and rollback | Place a replacement on staging with TLS and production routing. Check forms, assets, large and small screens, production indexing policy, structured answers and monitoring. Keep the old service available during cutover. Verify traffic, leads and mail, and rehearse rollback before terminating the original account. |

If the only material retained is this recovery, the public experience can still be edited and relaunched after the missing services are replaced. Server-side business rules and historical records cannot be recreated reliably from public HTML. Hidden and unlinked content remains unknown. If an export is impossible, document what the owner accepts losing before authorizing deletion.
