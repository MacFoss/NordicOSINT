import json
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Optional

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS

from app.config import settings

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/tiff", "image/heic", "image/heif"}
VIDEO_TYPES = {
    "video/mp4", "video/quicktime", "video/x-msvideo", "video/webm",
    "video/mpeg", "video/x-matroska",
}

RELEVANT_EXIF_KEYS = {
    "DateTime", "DateTimeOriginal", "DateTimeDigitized",
    "Make", "Model", "Software", "Artist", "Copyright",
    "ImageDescription", "UserComment", "HostComputer",
    "GPSInfo", "GPSLatitude", "GPSLongitude", "GPSAltitude",
    "LensModel", "SerialNumber",
}


@dataclass
class MediaFile:
    filename: str
    content_type: str
    data: bytes
    saved_path: Optional[Path] = None


@dataclass
class MetadataReport:
    filename: str
    media_type: str  # image | video
    file_size: int
    relevant_fields: dict[str, Any] = field(default_factory=dict)
    all_metadata: dict[str, Any] = field(default_factory=dict)
    has_sensitive: bool = False
    sensitive_reasons: list[str] = field(default_factory=list)


def save_uploads(investigation_id: str, files: list[MediaFile]) -> None:
    dest = Path(settings.media_upload_dir) / investigation_id
    dest.mkdir(parents=True, exist_ok=True)
    for mf in files:
        path = dest / mf.filename
        path.write_bytes(mf.data)
        mf.saved_path = path


def analyze_media_file(mf: MediaFile) -> MetadataReport:
    if mf.content_type in IMAGE_TYPES or _is_image(mf.filename):
        return _analyze_image(mf)
    if mf.content_type in VIDEO_TYPES or _is_video(mf.filename):
        return _analyze_video(mf)
    return MetadataReport(
        filename=mf.filename,
        media_type="unknown",
        file_size=len(mf.data),
        relevant_fields={},
        all_metadata={"error": "Ukjent filtype"},
    )


def _is_image(name: str) -> bool:
    return Path(name).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".heic"}


def _is_video(name: str) -> bool:
    return Path(name).suffix.lower() in {".mp4", ".mov", ".avi", ".webm", ".mkv", ".m4v"}


def _analyze_image(mf: MediaFile) -> MetadataReport:
    report = MetadataReport(
        filename=mf.filename,
        media_type="image",
        file_size=len(mf.data),
    )
    try:
        img = Image.open(BytesIO(mf.data))
        report.all_metadata["format"] = img.format
        report.all_metadata["mode"] = img.mode
        report.all_metadata["size"] = {"width": img.width, "height": img.height}

        exif = img.getexif()
        if exif:
            parsed = _parse_exif(exif)
            report.all_metadata["exif"] = parsed
            for key, val in parsed.items():
                if key in RELEVANT_EXIF_KEYS or key.startswith("GPS"):
                    report.relevant_fields[key] = val

        gps = _extract_gps(exif) if exif else None
        if gps:
            report.relevant_fields["gps_coordinates"] = gps
            report.has_sensitive = True
            report.sensitive_reasons.append("GPS-koordinater funnet i bildet")

        for key in ("Artist", "Copyright", "ImageDescription", "UserComment", "Make", "Model"):
            if key in report.relevant_fields:
                report.has_sensitive = True
                if f"Metadata: {key}" not in report.sensitive_reasons:
                    report.sensitive_reasons.append(f"Metadatafelt: {key}")

        for dt_key in ("DateTimeOriginal", "DateTime", "DateTimeDigitized"):
            if dt_key in report.relevant_fields:
                report.has_sensitive = True
                break

    except Exception as exc:
        report.all_metadata["error"] = str(exc)

    return report


def _parse_exif(exif) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for tag_id, value in exif.items():
        tag = TAGS.get(tag_id, str(tag_id))
        if tag == "GPSInfo":
            gps = {}
            for gps_tag_id, gps_val in value.items():
                gps[GPSTAGS.get(gps_tag_id, gps_tag_id)] = str(gps_val)
            out[tag] = gps
        else:
            try:
                out[tag] = value if isinstance(value, (int, float, str)) else str(value)
            except Exception:
                out[tag] = "<binary>"
    return out


def _extract_gps(exif) -> Optional[dict[str, float]]:
    try:
        gps_info = exif.get_ifd(0x8825)
        if not gps_info:
            return None

        def _ratio(v):
            if hasattr(v, "numerator"):
                return float(v)
            if isinstance(v, tuple) and len(v) == 2 and v[1]:
                return v[0] / v[1]
            return float(v)

        lat = gps_info.get(2)
        lat_ref = gps_info.get(1, b"N").decode() if gps_info.get(1) else "N"
        lon = gps_info.get(4)
        lon_ref = gps_info.get(3, b"E").decode() if gps_info.get(3) else "E"

        if not lat or not lon:
            return None

        lat_d = _ratio(lat[0]) + _ratio(lat[1]) / 60 + _ratio(lat[2]) / 3600
        lon_d = _ratio(lon[0]) + _ratio(lon[1]) / 60 + _ratio(lon[2]) / 3600
        if lat_ref == "S":
            lat_d = -lat_d
        if lon_ref == "W":
            lon_d = -lon_d

        return {"latitude": round(lat_d, 6), "longitude": round(lon_d, 6)}
    except Exception:
        return None


def _analyze_video(mf: MediaFile) -> MetadataReport:
    report = MetadataReport(
        filename=mf.filename,
        media_type="video",
        file_size=len(mf.data),
    )

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        report.all_metadata["note"] = "ffprobe ikke installert — kun filinfo"
        report.relevant_fields["file_size_mb"] = round(len(mf.data) / 1_048_576, 2)
        return report

    tmp = Path(settings.media_upload_dir) / "_tmp" / mf.filename
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        tmp.write_bytes(mf.data)
        proc = subprocess.run(
            [
                ffprobe, "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", str(tmp),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            report.all_metadata["error"] = proc.stderr[:200]
            return report

        data = json.loads(proc.stdout)
        fmt = data.get("format", {})
        tags = fmt.get("tags", {})
        report.all_metadata["format"] = {
            "duration": fmt.get("duration"),
            "bit_rate": fmt.get("bit_rate"),
            "format_name": fmt.get("format_name"),
        }
        report.all_metadata["tags"] = tags

        streams = []
        for s in data.get("streams", []):
            streams.append({
                "codec": s.get("codec_name"),
                "type": s.get("codec_type"),
                "width": s.get("width"),
                "height": s.get("height"),
                "duration": s.get("duration"),
            })
        report.all_metadata["streams"] = streams

        relevant_tag_keys = {
            "creation_time", "date", "encoder", "title", "author", "artist",
            "comment", "description", "location", "com.apple.quicktime.location.",
            "com.apple.quicktime.make", "make", "model", "software",
        }
        for key, val in tags.items():
            key_lower = key.lower()
            if key_lower in relevant_tag_keys or any(
                k in key_lower for k in ("location", "gps", "author", "creator", "date")
            ):
                report.relevant_fields[key] = val

        if report.relevant_fields:
            report.has_sensitive = True
            report.sensitive_reasons.append("Metadata i videofil")

        for s in streams:
            if s.get("width"):
                report.relevant_fields["resolution"] = f"{s['width']}x{s['height']}"
                break

        if tags.get("creation_time"):
            report.relevant_fields["creation_time"] = tags["creation_time"]

    except Exception as exc:
        report.all_metadata["error"] = str(exc)
    finally:
        tmp.unlink(missing_ok=True)

    return report
