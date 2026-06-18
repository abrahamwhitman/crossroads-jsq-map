# Neighborhood Oral History Project
## Interactive Map — Technical Specification & Content Guide

*Working document for site development*

---

## 1. Overview

The interactive map is the centrepiece feature of the oral history site. It displays a neighbourhood street map with clickable markers at historically significant locations. Selecting a marker opens a detail panel showing archival photographs, audio clips from resident interviews, and contextual information about that place.

The map is built as a self-contained HTML/CSS/JavaScript file that can be embedded into the existing Squarespace site via a Code Block, or deployed as a standalone page on GitHub Pages or Netlify. All content is driven by external data files so that new landmarks and media can be added without touching the map code itself.

---

## 2. Technology Stack

### Mapping Library: Leaflet.js

Leaflet.js is a lightweight, open-source JavaScript mapping library. It handles marker placement, zoom, pan, click events, and popups. It is well-documented and widely used for exactly this kind of local history project.

### Map Tiles

The visual map background is served as tiles — small image squares that Leaflet assembles into the full map view. Two options are being considered:

- **OpenStreetMap** — free, no API key required, community-maintained
- **Mapbox** — more polished cartographic styling, generous free tier, requires a free API key

### Page Layout

The map page uses a two-column layout:

- **Left column (approx. 60% width):** the interactive map, filling most of the viewport height
- **Right column (approx. 40% width):** a detail panel, initially showing a prompt to select a landmark, updating dynamically when a marker is clicked

### Detail Panel Contents

When a landmark marker is clicked, the right panel populates with:

- Landmark name and address
- Short descriptive paragraph
- Era/decade label and current status (standing, demolished, altered)
- Historical photographs displayed as a scrollable gallery, each with caption and photo credit
- Audio clips displayed as mini players — each showing speaker name, date depicted, a caption, and a link to the full interview recording

### Hosting

Assets (JSON data file, images, audio) cannot be stored on Squarespace. They will be hosted externally:

- **GitHub repository** — free, version-controlled, suitable for the JSON data file and smaller assets
- **Cloudflare R2 or Amazon S3** — better for larger audio files and high-resolution images

The map embed code references these external URLs, so the arrangement is invisible to site visitors.

---

## 3. Data Structure

All map content lives in a single JSON file. Each landmark object contains its own nested array of associated media items, creating a one-to-many relationship between places and their photographs and audio clips.

### JSON Structure

```json
[
  {
    "id": "corner-grocery",
    "name": "Corner Grocery Store",
    "lat": 40.7128,
    "lng": -74.0060,
    "address": "123 Main St",
    "description": "Family-owned grocery operated by the Marino family 1940-1978.",
    "decade_established": "1940s",
    "status": "demolished",
    "media": [
      {
        "media_id": "m001",
        "type": "audio",
        "date_depicted": "",
        "decade": "1960s",
        "caption": "Rosa describes her father opening the store each morning.",
        "speaker": "Rosa Marino",
        "interview_date": "2023-04-12",
        "file": "audio/rosa-marino-01.mp3",
        "full_interview_url": "https://youtu.be/xxxxx",
        "credit": ""
      },
      {
        "media_id": "m002",
        "type": "photo",
        "date_depicted": "1958",
        "decade": "1950s",
        "caption": "Summer street fair outside the store.",
        "speaker": "",
        "interview_date": "",
        "file": "images/grocery-1958.jpg",
        "full_interview_url": "",
        "credit": "Marino family collection"
      }
    ]
  }
]
```

### Field Reference — Landmark

| Field | Description |
|---|---|
| `id` | Unique slug with no spaces or special characters, used to link media items to this landmark (e.g. `corner-grocery`) |
| `name` | Public display name shown on the map marker and detail panel heading |
| `lat` / `lng` | Decimal degree coordinates. Obtained by right-clicking the location in Google Maps |
| `address` | Street address for display in the panel |
| `description` | Short paragraph of public-facing historical context (2–4 sentences) |
| `decade_established` | Approximate decade the landmark was established, e.g. `1940s` |
| `status` | Current state of the physical location: `standing`, `demolished`, or `altered` |
| `media` | Nested array of all associated photographs and audio clips |

### Field Reference — Media Item

| Field | Description |
|---|---|
| `media_id` | Unique identifier for this media item, e.g. `m001`, `m002` |
| `type` | One of: `audio`, `photo`, or `video` |
| `date_depicted` | The specific year shown or discussed, if known (e.g. `1958`). Leave blank if unknown |
| `decade` | The approximate decade depicted, used for grouping and display (e.g. `1950s`) |
| `caption` | Public-facing description of the photograph or audio clip content |
| `speaker` | Name of the interview subject. Used for audio items only |
| `interview_date` | Date the recording was made, in `YYYY-MM-DD` format. Audio items only |
| `file` | Relative path to the media file (e.g. `audio/rosa-marino-01.mp3`) |
| `full_interview_url` | Link to the complete interview recording, e.g. a YouTube or archive.org URL |
| `credit` | Attribution for photographs: donor name, archive name, or photographer |

---

## 4. Source Spreadsheet

Because editing nested JSON by hand is impractical, all content is maintained in a two-sheet Excel/Google Sheets spreadsheet. The spreadsheet is exported to CSV and converted to the nested JSON format required by the map. A formatted template spreadsheet has been created for the project.

### Sheet 1: Landmarks

One row per physical location. Columns correspond directly to the top-level landmark fields in the JSON. The `landmark_id` column is the key that links rows in the Media sheet to their parent location.

### Sheet 2: Media

One row per photograph or audio clip. The `landmark_id` column must exactly match an `id` value in the Landmarks sheet — this is what creates the one-to-many relationship. A single landmark may have any number of associated media rows.

### Conversion Workflow

The two CSV exports are converted to nested JSON in one of three ways:

- Paste both CSVs into Claude and request conversion — takes seconds
- A small conversion script (written by Claude) that reads the CSVs and outputs the JSON automatically
- Google Sheets add-ons that export directly to JSON

The resulting JSON file is committed to the GitHub repository, and the map reads it from there on every page load.

---

## 5. Adding and Updating Content

### Near-Term Workflow

For the initial build, the simplest update workflow is:

1. Add or edit rows in the spreadsheet (Landmarks or Media sheet)
2. Export both sheets as CSV
3. Paste into Claude and request updated JSON
4. Commit the new JSON file to GitHub — the live map updates automatically

### Future Enhancement: Admin Form

A lightweight admin page with a web form could allow adding landmarks without editing files directly. Because a browser-based form cannot write files to a server, the practical options are:

- **GitHub API approach** — the form submits data via the GitHub API, which writes directly to the JSON file in the repository and triggers an automatic redeploy
- **Decap CMS** — a free, open-source content management layer that connects to a GitHub repository and provides a ready-made form interface configured to match the landmark data structure. Handles authentication without requiring a custom login system

### Authentication

If an admin form is implemented, a simple login gate is sufficient — the project needs at most two or three admin users. Decap CMS includes this out of the box. Netlify Identity is another lightweight option for sites hosted on Netlify. Building a custom authentication system is not necessary or recommended.

---

## 6. Embedding in Squarespace

The map is delivered as a single self-contained HTML file (with CSS and JavaScript inline). To embed it in the Squarespace site:

1. Add a Code Block to the relevant Squarespace page
2. Paste the map embed code into the Code Block
3. The map renders within the Squarespace page layout, inheriting whatever width the Code Block occupies

Note that Squarespace does not allow uploading arbitrary files (JSON, audio, images) to its servers. All media assets and the JSON data file must be hosted externally as described in Section 2.

---

## 7. Development Plan

### Phase 1 — Static Map (Current)

- Finalise landmark and media data structure
- Populate spreadsheet template with initial landmarks
- Set up GitHub repository
- Build map page with Leaflet, OpenStreetMap tiles, and sample data
- Test embed in Squarespace Code Block

### Phase 2 — Media Integration

- Upload audio files and images to hosting service
- Update JSON with correct file paths
- Implement detail panel with photo gallery and audio mini-players
- Style panel to match site design

### Phase 3 — Admin Workflow (Optional)

- Evaluate Decap CMS vs GitHub API form approach
- Implement chosen solution
- Document update process for non-technical collaborators
