"""Stage byte-verified historical implementations from src for the EE recipes."""
from pathlib import Path
import hashlib
import shutil

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "third_party/historical_refs/snes9x-1.41-1-core"
PRESERVED = ROOT / "src/snes9x/historical_reference"
UNITS = (
    '2XSAI.CPP',
    'APU.CPP',
    'CHEATS.CPP',
    'CLIP.CPP',
    'CPU.CPP',
    'CPUEXEC.CPP',
    'CPUOPS.CPP',
    'DMA.CPP',
    'DSP1.CPP',
    'DSP1EMU.C',
    'GFX.CPP',
    'GLOBALS.CPP',
    'LOADZIP.CPP',
    'MEMMAP.CPP',
    'SA1CPU.CPP',
    'SDD1.CPP',
    'SNAPSHOT.CPP',
    'SNES9X.CPP',
    'SOUNDUX.CPP',
    'SPC700.CPP',
    'TILE.CPP',
    'c4.cpp',
    'c4emu.cpp',
    'cheats2.cpp',
    'data.cpp',
    'dsp2emu.c',
    'fxemu.cpp',
    'fxinst.cpp',
    'obc1.cpp',
    'ppu.cpp',
    'sa1.cpp',
    'seta.cpp',
    'seta010.cpp',
    'seta011.cpp',
    'seta018.cpp',
    'snaporig.cpp',
    'sound.cpp',
    'spc7110.cpp',
    'srtc.cpp',
)


HEADERS = (
    '65c816.h',
    'MEMMAP.H',
    'apu.h',
    'cpuaddr.h',
    'cpuexec.h',
    'cpumacro.h',
    'cpuops.h',
    'getset.h',
    'port.h',
    'ppu.h',
    'snes9x.h',
    'dma.h',
    'dsp1.h',
    'fxemu.h',
    'fxinst.h',
    'gfx.h',
    'pixform.h',
    'sa1.h',
    'soundux.h',
    'spc700.h',
    'tile.h',
    '3d.h',
    'SDD1.H',
    'apumem.h',
    'c4.h',
    'cheats.h',
    'copyright.h',
    'debug.h',
    'display.h',
    'font.h',
    'messages.h',
    'missing.h',
    'netplay.h',
    'obc1.h',
    'sar.h',
    'screenshot.h',
    'seta.h',
    'snaporig.h',
    'snapshot.h',
    'spc7110.h',
    'srtc.h',
)
FILES = UNITS + HEADERS


def preserved_source(unit: str) -> bytes:
    if unit not in FILES:
        raise ValueError(f"unregistered historical file: {unit}")
    pins = dict((name, sha) for sha, name in (
        line.split(maxsplit=1) for line in (CORE / "SOURCE.sha256").read_text().splitlines()
    ))
    archived = (CORE / unit).read_bytes()
    if hashlib.sha256(archived).hexdigest() != pins[unit]:
        raise ValueError(f"pinned historical archive differs: {unit}")
    recovered = (PRESERVED / unit).read_bytes().decode("utf-8").encode("latin-1")
    if recovered != archived:
        raise ValueError(f"preserved source differs from pinned upstream: {unit}")
    return recovered


def verified_inputs(original: Path) -> dict[str, bytes]:
    """Check both archive extraction and preserved src before writing."""
    preserved = {unit: preserved_source(unit) for unit in FILES}
    for unit, data in preserved.items():
        if (original / unit).read_bytes() != data:
            raise ValueError(f"extracted historical archive differs: {unit}")
    return preserved


def stage_pristine(original: Path) -> None:
    """Use src bytes in the disposable extracted build cache at the same path.

    Old GCC records source paths inside ELF objects. Reusing the original
    extraction path preserves that metadata as well as code and data.
    All files must be byte-identical before any writes; the pinned archive
    and the reference fixture under third_party are never changed.
    """
    if not original.resolve().is_relative_to((ROOT / "build").resolve()):
        raise ValueError("pristine staging requires an extracted build directory")
    for unit, data in verified_inputs(original).items():
        (original / unit).write_bytes(data)


def stage_layout(original: Path, layout: Path, *, dirs_exist_ok: bool = False) -> None:
    """Retain the complete archive header layout; source bodies come from src.

    Validate the extracted archive and the src copy before touching layout.
    Existing PS2 patches run only after this staging step.
    """
    preserved = verified_inputs(original)
    shutil.copytree(original, layout, dirs_exist_ok=dirs_exist_ok)
    for unit, data in preserved.items():
        (layout / unit).write_bytes(data)
