# Verify a photo

Establish where and when a photo was taken, and whether it is what it claims to be.

## When to use it

A photo is offered as evidence of an event at a place and time. You need the three dimensions of [verification](../process/verification.md): source, file and content.

## Prerequisites

- The photo file (preferably the original, not a screenshot), or its URL.
- The claim: place, time, event.

## Steps

1. **Preserve first.** Add the file as evidence and note where it came from:

   ```
   akita evidence add C:\case\photo.jpg --source "https://t.me/channel/1234, downloaded 2026-12-30"
   ```

2. **File.** Read metadata and fingerprint with [FileLab](../reference/tools/filelab.md):

   ```
   akita tool run filelab -p file=C:\case\photo.jpg
   ```

   Look at: type signature versus extension, EXIF date and GPS, camera model and serial number, XMP editing software and AI markers, C2PA credentials.

3. **Earlier copies.** Run [LensLab](../reference/tools/lenslab.md) with the image URL and open the engines suited to the region (Yandex for Eastern Europe, Google Lens, Bing, TinEye):

   ```
   akita tool run lenslab https://example.com/photo.jpg
   ```

   The earliest copy found gives an upper bound for the creation date. A copy older than the claimed event refutes the claim.

4. **Place.** Identify features (signs, skyline, road layout, vegetation). Check candidates with [GeoQuery](../reference/tools/geoquery.md) and street-level imagery; triangulate a camera position from known landmarks with [RayLab](../reference/tools/raylab.md):

   ```
   akita tool run geoquery -p coords="50.45,30.52" -p tags="amenity=place_of_worship" -p radius=1500
   akita tool run raylab "50.4501,30.5234 @ 120; 50.4489,30.5301 @ 250"
   ```

5. **Time.** Measure a shadow and compare it with the Sun at the claimed time with [Gnomon](../reference/tools/gnomon.md). For an unknown place, [ShadowFinder](../reference/tools/shadowfinder.md) gives the band of possible locations:

   ```
   akita tool run gnomon -p coords="50.45,30.52" -p time="2026-03-14T09:30:00+02:00" -p object_height=3
   ```

6. **Source.** Who published it first? Check the account: creation date ([LinkScope](../reference/tools/linkscope.md) decodes platform IDs), history, earlier posts from the same place.

7. **Record the card.**

   ```
   akita verify set <hash> --source C --info 2 \
         --file "EXIF stripped (platform); no earlier copy in Yandex, Google, TinEye" \
         --content "geolocated to 50.4501,30.5234 (church, tram line); shadows consistent with 09:00-10:00" \
         --verdict verified --note "geolocation.md"
   ```

## Expected result

A verification card with grades and reasons, a note with the geolocation steps (screenshots as evidence), and LogVault entries for every tool run.

## When something fails

- No metadata: normal for social-media copies; ask for the original or rely on content.
- No match anywhere: absence of earlier copies is weak evidence; say so in the card.
- Conflicting features: write both readings in the note and keep the verdict `in progress`.
