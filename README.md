# officialsites — 공고 알리미

미국 상무부(BIS) 공고가 Federal Register에 올라올 때마다 알림을 보낸다.
중국 상무부(MOFCOM) 공고는 추후 추가 예정.

## 동작
- GitHub Actions가 매시 17분에 `python -m src.watch` 실행
- `state/seen.json`에 없는 공고만 알림 → 목록을 갱신해 자동 커밋
- 최초 실행(state 파일 없음)은 알림 없이 현재 목록만 기록

## 알림 설정 (텔레그램)
저장소 Settings → Secrets and variables → Actions 에 등록:
- `TELEGRAM_BOT_TOKEN` — @BotFather 에서 발급
- `TELEGRAM_CHAT_ID` — 봇에게 메시지를 보낸 뒤 `getUpdates` 로 확인

Secrets가 없으면 알림이 로그(stdout)에만 출력된다.

## 로컬 테스트
```bash
python -m src.watch --dry-run   # 전송/상태 저장 없이 출력만
```

## 소스 추가
`src/sources/` 에 `fetch()` 가 아래 키를 가진 dict 리스트를 반환하는 모듈을 만들고
`src/watch.py` 의 `SOURCES` 에 등록한다: `id, source, title, type, date, url, summary`.
감시 기관은 `src/sources/us_commerce.py` 의 `AGENCIES` 로 조정한다.
