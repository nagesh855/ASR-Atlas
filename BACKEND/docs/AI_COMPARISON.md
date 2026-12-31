# Phase 7 AI Image Comparison

## Provider Policy

Local CV comparison is the default.

Gemini Vision is disabled unless:

```text
GEMINI_APPROVED=true
GEMINI_API_KEY=<approved key>
```

External AI may only receive real government/project images after written authorization
and appropriate data protection safeguards.

## Result Categories

The API returns exactly one:

- visible_progress
- no_visible_change
- possible_damage
- cannot_compare

AI output does not certify:

- work quantity
- bill amount
- payment
- work completion
- contractor misconduct

Human reviewers make official decisions.

## Baseline

When no baseline exists, the first suitable current image is saved as the baseline.

The comparison returns `cannot_compare` because no previous image existed.

## Previous Inspection

The latest previous inspection with a current image is selected.

If no previous inspection image exists, the baseline is used where available.

The comparison records actual inspection gap days.

## Viewpoint Matching

Comparison requires:

- GPS distance <= 50 meters
- perceptual hash distance <= 10

If either fails, the result is `cannot_compare` with viewpoint mismatch.

## Image Quality

Quality validation checks:

- valid JPEG/PNG
- dimensions
- blur variance
- brightness
- contrast
- quality score

Unsuitable images return `cannot_compare`.

## Storage

Production storage must use:

```text
STORAGE_BACKEND=s3
S3_ENDPOINT_URL
S3_BUCKET
S3_ACCESS_KEY
S3_SECRET_KEY
```

S3 objects are private with AES-256 server-side encryption.

Signed URLs expire after `SIGNED_URL_SECONDS`.

Local storage is development-only. Production rejects local storage.

## AI Record

AIComparison records:

- provider
- model
- comparison timestamp
- previous/current image references
- previous/current SHA-256
- quality information
- viewpoint match/distance
- perceptual hash distance
- actual inspection gap
- result category
- explanation
- review decision from ReviewDecision
