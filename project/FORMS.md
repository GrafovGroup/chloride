# Interaction and delivery handoff

The independent project runs each public control locally. Form entry is for synthetic test data only. Requests never leave the preview. The production contract below comes from the visible forms and client scripts. No live form or API was invoked to test delivery.

## Forms and validation

| Form | English path | French path | Payload type |
| --- | --- | --- | --- |
| Quote | `/request-a-quote` | `/fr/demander-une-soumission` | `quote` |
| Contact | `/contact` | `/fr/contact` | `contact` |

The four original form fragments, French labels and option text are editable in the corresponding `pages/{language}/…/body.html` files. Form labels, order and control names are significant. The quote anchor is `#quote-form`.

| Field | Applies to | Input and browser checks |
| --- | --- | --- |
| `website` | Both | Offscreen text input, no tab stop, aria-hidden, autocomplete off. This resembles a honeypot. The client includes it in the payload. Server treatment is unknown. |
| `product` | Quote | Required select. Placeholder disabled, six localized names. |
| `volume` | Quote | Optional text, no unit or numerical check. |
| `deliveryPoint` | Quote | Required text asking for delivery city or postal code. No pattern check. |
| `name` | Both | Required text. |
| `company` | Contact | Optional text. |
| `email` | Both | Required email input. Trim for testing against `/^[^\s@]+@[^\s@]+\.[^\s@]+$/`. |
| `phone` | Both | Optional telephone input with tel keyboard. Normalize after required and email validation pass. |
| `message` | Both | Required textarea. Four rows for quote, five for contact. Markup sets `minlength="10"` but the original form uses `novalidate`. The observed JS checks only trimmed non-emptiness here. |

The quote page reads `?product=` on load. The homepage product selector updates one pressed state, the minimum temperature and form line, and the Continue link. Its link uses the same English slug in both languages. The localized option text becomes the form value. An absent or unmatched slug leaves the placeholder selected.

| Query slug | English value | French value |
| --- | --- | --- |
| `calcium-chloride` | Calcium Chloride | Chlorure de calcium |
| `magnesium-chloride` | Magnesium Chloride | Chlorure de magnésium |
| `sodium-chloride` | Sodium Chloride | Chlorure de sodium |
| `potassium-chloride` | Potassium Chloride | Chlorure de potassium |
| `rock-salt` | Rock Salt (Road Salt) | Sel gemme (sel de voirie) |
| `ice-melt-blend` | Ice Melt Blend | Fondant mélangé |

Both forms reject empty trimmed required fields, display an alert and mark affected controls with `aria-invalid`. Edits clear that field’s invalid state. For a nonempty phone, remove everything except digits and plus signs, then count digits. A leading plus accepts 8–15 digits. Otherwise ten digits gain the +1 prefix, or eleven starting with 1 gain a plus sign. Any other nonempty entry gives an inline alert. Only the normalized telephone value is written back to the control. Most other strings, including the optional values, go through FormData as entered.

## Browser request contract

The shared production client intercepts submit, disables the button while pending and sends a JSON `POST` to same-origin `/api/quote` with `Content-Type: application/json`. No API credentials appear in this code path. It combines the page context with all submitted fields by name. No file upload was present. Optional untouched fields are empty strings.

Example quote payload using invented values

```json
{
  "locale": "en",
  "formType": "quote",
  "page": "/request-a-quote",
  "attribution": {
    "referrer": null,
    "landing_page": "/products",
    "utm": null
  },
  "website": "",
  "product": "Calcium Chloride",
  "volume": "10 t",
  "deliveryPoint": "Toronto, ON",
  "name": "Example Test",
  "email": "example@example.invalid",
  "phone": "+14165550100",
  "message": "Synthetic quote request"
}
```

Example French contact payload

```json
{
  "locale": "fr",
  "formType": "contact",
  "page": "/fr/contact",
  "attribution": {
    "referrer": null,
    "landing_page": "/fr/contact?utm_source=test",
    "utm": {"utm_source": "test"}
  },
  "website": "",
  "name": "Exemple Test",
  "company": "",
  "email": "example@example.invalid",
  "phone": "",
  "message": "Essai hors ligne"
}
```

The page is the current pathname. The production client keeps attribution under `localStorage.lh_attr`. It initializes on navigation and may replace an unattributed first visit when an external referrer or campaign arrives. Referrer is null or an external URL up to 2,000 characters. Landing page is pathname plus query up to 2,000 characters. The optional campaign object keeps nonempty values for `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `gclid`, `msclkid`, `fbclid` and `ref`, each limited to 500 characters. The fallback when storage fails is a fresh attribution reading. The independent preview omits this collection.

The client tests only `response.ok` and ignores the response body. On a 2xx response the production form is replaced by a focused, scrolled status panel. Non-2xx or network failures restore the button and show the localized alert. The English production messages are “Thanks — your request has been sent. We'll be in touch shortly.” and “Something went wrong. Please try again or call us.” French messages are “Merci — votre demande a été envoyée. Nous vous contacterons sous peu.” and “Une erreur est survenue. Réessayez ou appelez-nous.”

The offline version uses an explicit simulation notice while the form has focus and confirms that nothing was sent or saved. It reproduces the client validation and focused status panel. No fetch, pending state or server response is simulated. A page policy also blocks form destinations and script network connections independently of the submit handler. Phone links keep the original `tel:18334024567` action and can open a dialler if intentionally selected.

## Tracking and experiments

- The served HTML loads `https://app.wtf.ca/hm.js?p=chloride`. Its client supports mouse, touch, click, scroll and session events. Config includes input masking and sampling. It can load `/hm-record.js` for session replay and use the hub’s `/api/hm/sessions/start`, `/api/hm/events/batch`, `/api/hm/rr/batch` and `/api/hm/sessions/end` paths. It can retain session and visitor identifiers in browser storage.
- It also loads `https://uhnwi.ai/xp.js` with site `chloride` and hub `https://uhnwi.ai`. The script supports visit and consent handling, experiment assignment, page overrides, event beacons and a lead signal associated with successful form operations. It references `/api/visit`, `/api/xp/assign` and `/api/xp/event`. Which experiments were active and whether records reached an analytics or CRM account remain unknown.
- Both scripts and attribution tracking are absent from the build. Views reproduce the captured base content. No per-visitor variant or historic analytics are available through the static archive.

## What still needs a server

1. Recover the original project, administrator accounts, data, old leads, consent records, analytics, delivery logs, service configuration and credentials separately if available. A public contact address cannot establish where either form delivers.
2. Confirm the responsible recipient or CRM queue, bilingual responses, escalation paths, retention, consent, deletion process and expected response time. Restore mailbox access independently. Recreate send permissions, mail authentication and bounce handling using protected server configuration.
3. Implement server-side request validation and explicit limits for all public input. Establish spam prevention, rate limits, error handling, recipient safety, duplicate suppression, durable lead storage and delivery monitoring. Define what counts as acceptance before returning success. Do not rely on the browser’s checks.
4. In a private staging copy connect the handler to a test sink, update the form code and preview policy deliberately, and test successful delivery, retries, invalid fields, network failure and accessibility in both languages. Validate the exact downstream receipt before accepting customer traffic. Review privacy and consent requirements before enabling any tracking.
5. Review supplier claims and availability with the business. Public pages describe quotes, shipping, SDS and certificates. Pricing logic, inventory, shipment handling and document fulfilment were not present in the public controls.

## Source map

The archive’s original chunks `0ikj502foisga.js` (forms), `0bct_y8kg9.yx.js` (attribution, navigation and scroll), `14rpx4.q2~.t7.js` (homepage), `08~nthhctly6y.js` (FAQ) and `09nto0gkbm7no.js` (shared content) are under `site/_next/static/chunks/` at the repository root. Study those as source records. Serve only an export from this project. No separate public search box, filters, account, shopping cart or calculator appeared in the captured routes.
