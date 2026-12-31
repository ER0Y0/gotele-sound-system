"""Decides whether another video is the same recording as a song that is no longer there. When in doubt, it is not."""
import re
import unicodedata

# words that change nothing about what is heard
FILLER = set("official oficial music video videoclip clip audio lyric lyrics letra letras visualizer visualiser hd hq 4k uhd 1080p 720p "
             "full song remaster remastered remasterizado remasterizada digital version album original explicit stereo".split())
# who sings it when it is not the artist
OTHERS = set("tribute karaoke cover covers instrumental instrumentals remix remixes nightcore slowed sped reverb 8d lullaby orchestra lofi acoustic piano live parody "
             "vivo directo acustico acustica demo unplugged edit".split())
NOTE = r"[(\[][^)\]]*[)\]]"
CHANNEL = re.compile(r"(\s*-\s*topic|\s*vevo|\s*official(\s+channel)?|\s*oficial|\s+music|\s+band|\s+tv)$", re.I)


def words(text):
    text = unicodedata.normalize("NFKD", (text or "").lower().replace("&", " and ").replace("$", "s"))
    text = "".join(c for c in text if not unicodedata.combining(c)).replace("'", "").replace("’", "")
    return re.findall(r"\w+", text)


def core(title):
    """The words that name the song and its version. «Live», «Slowed» or «Remix» stay; «Official Video» and «Remastered 2011» go."""
    title = re.sub(r"[(\[]\s*(feat|ft|featuring)\b[^)\]]*[)\]]", " ", title or "", flags=re.I)
    # only the names go: what comes after them may be «(Live)»
    title = re.sub(r"\s(feat|ft|featuring)\b\.?\s.*?(?=\s-\s|[(\[]|$)",
                   lambda m: " ".join(["", *(w for w in words(m[0]) if w in OTHERS), ""]), title, flags=re.I)
    found = words(title)
    remaster = any(w.startswith("remaster") for w in found)
    out = [{"pt": "part", "ii": "2", "iii": "3"}.get(w, w) for w in found
           if w not in FILLER and not (remaster and re.fullmatch(r"(19|20)\d\d", w))]
    return out or found


def same_artist(wanted, other):
    a, b = (words(CHANNEL.sub("", x or "") or x) for x in (wanted, other))
    if not a or not b:
        return False
    short, long = sorted(("".join(a), "".join(b)), key=len)
    drop = {"the", "and"}
    first = words(re.split(r",|&|\bfeat|\bft\b", wanted, flags=re.I)[0])
    return short == long or len(short) > 5 and long.startswith(short) or set(a) - drop == set(b) - drop or bool(set(first) - drop) and first == b[:len(first)]


def readings(found):
    """The ways a video's title may name its artist and its song: (artist, title, whether it is the artist's own channel)."""
    title, channel = found.get("title") or "", found.get("channel") or found.get("uploader") or ""
    yield channel, title, True
    for dash in (" - ", " – ", " — ", "- ", ": "):
        if dash in title:
            left, right = title.split(dash, 1)
            yield left, right, False
            yield right, left, False


def same_song(item, found):
    """How far it is, 0 is the best, or None if it is not clearly the same recording."""
    long, other = item.get("duration"), found.get("duration")
    if not long or not other or found.get("id") == item["id"]:
        return None
    apart = abs(long - other)
    if apart > max(4, min(long * .025, 8)):
        return None
    channel = found.get("channel") or found.get("uploader") or ""
    asked = set(words(item["title"])) | set(words(item["artist"]))
    if OTHERS & (set(words(channel)) | set(words(found.get("title")))) - asked:
        return None
    for artist, title, own in readings(found):
        for note in re.findall(NOTE, artist) if not own else ():  # «Song - Artist (8 bit)»: the note is about the song
            if note.lower() not in item["artist"].lower():
                title, artist = f"{title} {note}", artist.replace(note, " ")
        if same_artist(item["artist"], artist) and core(title) == core(item["title"]):
            return 2 * apart + (0 if own or same_artist(item["artist"], channel) else 5)
    return None


def best(item, results, limit=3):
    """The ids of the videos that are the same song, the surest first."""
    results = [r for r in results if r and r.get("id")]
    if not item.get("duration"):  # a video that asks for the age still shows up in the search
        item = {**item, "duration": next((r.get("duration") for r in results if r["id"] == item["id"]), None)}
    scores = {r["id"]: same_song(item, r) for r in results}
    return sorted((i for i, s in scores.items() if s is not None), key=scores.get)[:limit]
