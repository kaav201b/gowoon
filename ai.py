"""고운고 페이지 AI 문구 받아 오기 (update.py에서 호출).

AI 문구는 버스 Apps Script 프로젝트(makeAiNotes)가 하루 3번 미리 만들어 둡니다.
여기서는 그 웹 앱의 ?t=ai 주소에서 저장된 문구만 받아 DATA["ai"]에 넣습니다.
→ GitHub에는 AI 키가 필요 없습니다. (키는 Apps Script 스크립트 속성에만)

알레르기 성분은 AI 없이 급식표 번호로 여기서 계산합니다.
"""
import json
import re
import urllib.request

# 학교 급식 알레르기 번호 (식품의약품안전처 표시 기준)
ALLERGY = {1: "난류", 2: "우유", 3: "메밀", 4: "땅콩", 5: "대두", 6: "밀", 7: "고등어", 8: "게",
           9: "새우", 10: "돼지고기", 11: "복숭아", 12: "토마토", 13: "아황산류", 14: "호두",
           15: "닭고기", 16: "쇠고기", 17: "오징어", 18: "조개류", 19: "잣"}


def allergens(meals):
    """급식 문자열들의 알레르기 번호 → '우유·대두·밀'"""
    nums = set()
    for m in meals:
        for grp in re.findall(r"\(([\d.\s]+)\)", m.get("m", "")):
            nums.update(int(x) for x in re.findall(r"\d+", grp) if int(x) in ALLERGY)
    return "·".join(ALLERGY[n] for n in sorted(nums))


def fetch_notes(url):
    """Apps Script 웹 앱에서 저장된 AI 문구 받기 (리다이렉트 따라감)"""
    with urllib.request.urlopen(url + ("&" if "?" in url else "?") + "t=ai", timeout=30) as r:
        o = json.loads(r.read().decode("utf-8"))
    if not isinstance(o, dict):
        raise RuntimeError("응답 형식 이상")
    return o


def build_ai(data, today):
    """DATA["ai"] = {model, made, days:{날짜: 챙길 것}, meals:{날짜: 한 줄}, pa:{수행 id: 오늘 할 일}, ideas:{수행 id: [아이디어]}, allergy:{날짜: 성분}}"""
    out = dict(data.get("ai") or {})
    url = (data.get("bus") or {}).get("live")
    try:
        if not url:
            raise RuntimeError("버스 웹 앱 주소(bus.live) 없음")
        n = fetch_notes(url)
        if n.get("days") or n.get("meals") or n.get("pa") or n.get("ideas"):
            out = {k: n.get(k) for k in ("model", "made", "days", "meals", "pa", "ideas") if n.get(k) is not None}
            print(f"AI 문구 받음: {n.get('model')}, {n.get('made')}")
        else:
            print("AI 문구 없음 (Apps Script makeAiNotes가 아직 안 돌았을 수 있음)")
    except Exception as e:   # 받아 오지 못하면 지난 문구 유지 (날짜가 맞을 때만 페이지에 표시됨)
        print("AI 문구 받기 건너뜀:", e)
    out["allergy"] = {k: allergens(d.get("meal") or []) for k, d in data.get("days", {}).items() if d.get("meal")}
    return out
