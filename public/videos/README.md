# Homepage hero media

The default homepage background is now the regular grove recording from `videos/banner-video.mp4`. The source recording is preserved locally and ignored by Git. `hero-loop.webm` is the VP9 source, `hero-loop.mp4` is the H.264 fallback, and `hero-poster.jpg` is displayed before playback or when motion is disabled. Mobile uses the same clip with a CSS crop.

| Default asset | Dimensions | Duration / frame rate | Size |
| --- | --- | --- | --- |
| `hero-loop.webm` | 1440 × 618 | 8.6 s / 30 fps | 1,015,016 bytes |
| `hero-loop.mp4` | 1440 × 618 | 8.6 s / 30 fps | 1,132,646 bytes |
| `hero-poster.jpg` | 1440 × 618 | First output frame | 132,012 bytes |

Both formats contain 258 frames and no audio. Both were fully decoded without errors. The regular source SHA-256 is `72B6805CA82E79CD97AFDB1229431A4B299CDAA7C30516154195B7B2F62B28B0` (35,676,640 bytes, approximately 8.61 s, 3120 × 1440).

Rebuild from the repository root:

```powershell
python tools/optimize_hero_video.py --ffmpeg ".tmp/hero-media-tools/extracted/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe"
```

The crop remains `2100:900:600:300` to exclude the outer HUD, followed by 1440 × 618 scaling at 30 fps. A 0.6-second wrap dissolve joins the end to a held first frame, followed by source 0–0.6 seconds, preserving the footage's speed. For 8.6 seconds the body is source 0.6–8.6 seconds and the fade offset is 7.4 seconds. Audio and source metadata are removed; the MP4 uses faststart.

## Seasonal selection

The original Halloween files were copied byte-for-byte to `hero-halloween-loop.webm`, `hero-halloween-loop.mp4` and `hero-halloween-poster.jpg` before replacing the defaults.

The `.home-hero` element in `index.html` configures selection:

- `data-hero-event="auto"`: follow the configured period.
- `data-halloween-start="10-10"`, `data-halloween-end="11-01"`, `data-event-timezone="Europe/Kyiv"`: show Halloween annually from October 10 at 00:00 through October 31; restore the regular grove November 1 at 00:00. October 10 is three weeks before October 31. The end date is exclusive; extend it if the game event lasts into November.
- `data-hero-event="halloween"`: force the Halloween assets.
- `data-hero-event="default"`: force the regular grove.
- Empty dates disable the automatic event; full ISO timestamps with explicit offsets can define a one-off period instead.

`js/hero-video.js` changes both sources and both poster treatments together. It uses Kyiv time regardless of the visitor's timezone, schedules future boundaries even after this year's event, and updates a page left open across a boundary. Reduced motion, hidden/offscreen pausing, and autoplay rejection still work with either set. Only the active video set is loaded.

Run `node tests/check_hero_video.js` for playback and seasonal boundary checks, and `python tests/check_home.py` for homepage routes and content. Refresh asset and controller cache hashes in `index.html` after subsequent edits.

## Preserved Halloween encoding

The following records describe the original 10-second Halloween assets, now stored under the `hero-halloween-*` names.

| Asset | Format | Dimensions | Duration / frame rate | Size |
| --- | --- | --- | --- | --- |
| `hero-halloween-loop.webm` | VP9 Profile 0, YUV420p | 1440 × 618 | 10.0 s / 30 fps | 1,147,341 bytes |
| `hero-halloween-loop.mp4` | H.264 High, YUV420p, faststart | 1440 × 618 | 10.0 s / 30 fps | 1,352,505 bytes |
| `hero-halloween-poster.jpg` | JPEG | 1440 × 618 | First frame of the optimized MP4 | 154,746 bytes |

### Rebuild Halloween

Place the original recording at `public/videos/hero-source.mp4`, then run from the repository root:

```powershell
python tools/optimize_hero_video.py --source public/videos/hero-source.mp4 --duration 10 --output-prefix hero-halloween-loop --ffmpeg ".tmp/hero-media-tools/extracted/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe"
```

`--ffmpeg-path` is an equivalent argument. A different FFmpeg executable can be used if it includes `libvpx-vp9` and `libx264`. The current portable executable is FFmpeg 7.1 from the `imageio-ffmpeg` 0.6.0 Windows wheel. The script does not install software or alter the recording; it replaces the three derived assets above.

Only source 0–10 seconds is used. `crop=2100:900:600:300` selects a 2100 × 900 region starting at source coordinates (600, 300), excluding the outer game HUD. The clip is resampled to 30 fps and scaled to 1440 × 618 with Lanczos.

The body contains source 0.6–10 seconds (9.4 seconds). The head contains source 0–0.6 seconds with a 0.6-second cloned first frame added by `tpad=start_duration=0.6:start_mode=clone` (1.2 seconds total). `xfade=transition=fade:duration=0.6:offset=8.8` dissolves the body into that held first frame, then plays source 0–0.6 seconds before returning to the body's source 0.6-second starting point. This produces exactly 10 seconds and 300 frames without changing the remaining footage's playback speed. Sample aspect ratio is 1:1, audio is removed, and container metadata is removed.

- WebM: `libvpx-vp9`, CRF 38, target bitrate `900k`, maximum bitrate `1100k`, buffer `1800k`, `cpu-used=4`, `row-mt=1`, four encoding threads.
- MP4: `libx264`, CRF 25, `veryfast`, YUV420p, four encoding threads, `+faststart`.
- Decoder and filter threads are limited to two. The poster is extracted from output frame zero with JPEG quality parameter `-q:v 2`.

### Original and verification

The source is 541,887,902 bytes: approximately 134.35 seconds, 3120 × 1440, H.264 at approximately 59.56 fps, with mono AAC audio. Its SHA-256 is:

```text
6AFD7A676876F9899D2CF3140B29F37A25D4B5D97DCC5F04EF98FC50FB7AD11E
```

`hero-source.mp4` is ignored by Git because the large editing source is only needed for local rebuilds. The optimized assets are kept with the site for static hosting and are not ignored. Temporary download tools and diagnostic frames live under the ignored `/.tmp/` directory.

Both final cropped videos were independently probed and fully decoded without errors. Each contains one video stream and no audio, at 1440 × 618, 30 fps, exactly 10.0 seconds, and 300 decoded frames. The MP4 `moov` atom at byte 32 precedes `mdat` at byte 4,243, confirming faststart. The JPEG opens at the expected dimensions. Asset byte counts and SHA-256 prefixes match the final encoding; the original recording's byte count and full SHA-256 remain unchanged.

## Press Kit gameplay download

`press-gameplay.mp4` contains the full recording, including its audio, for press and creator downloads. It is also included in `downloads/Lumen-Grove-Press-Media.zip` alongside the 23 original Press Kit images.

| Asset | Format | Dimensions | Duration / frame rate | Size |
| --- | --- | --- | --- | --- |
| `press-gameplay.mp4` | H.264 High, YUV420p, faststart; mono AAC, 44.1 kHz | 1560 × 720 | Full recording, 134.367 s / 30 fps | 16,754,482 bytes (16.8 MB) |

This version preserves the recording's full 13:6 frame without cropping or shortening it. It is encoded directly from the local `hero-source.mp4`, at half the original pixel dimensions, with Lanczos scaling and 30 fps. The original recording and homepage loops are preserved.

Video uses two-pass `libx264` with the `slow` preset, an average bitrate of `900k`, a maximum bitrate of `1200k`, a `2400k` buffer, and YUV420p. Audio uses AAC at `96k`, preserving the source's channels and 44.1 kHz sample rate. The MP4 uses `+faststart`. Two-pass encoding controls the total download size while allocating more detail to complex frames.

Before the winter update, the complete media archive was 48,999,121 bytes (49.0 MB), below 50 MB, and retained all 17 original images, the full gameplay recording, and its sound. The rebuilt MP4's duration and streams were verified, its `moov` atom precedes `mdat`, and both video and audio were fully decoded without errors. The archive passed CRC checks and all 18 media files match their source files. Visual comparisons at 5, 46, 90, and 126 seconds confirmed readable UI and lore text; fine water and foliage textures soften slightly with the smaller file.

After subsequent rebuilds, repeat the size, duration, stream, faststart, complete decode, archive integrity, and visual checks before publishing.

The winter update adds six original PNG screenshots to both press archives: the winter grove, residents, character customization, forest homes, the Wizard’s Tower, and gingerbread decorations. The complete media archive now contains 23 images and 1 gameplay video (64.0 MB). Archive CRCs, all existing media bytes, and all six new source images were verified after rebuilding.
