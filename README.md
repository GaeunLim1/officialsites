# officialsites — 공고 알리미

미국 상무부 BIS(수출통제) 관련 공고가 올라올 때마다 알림을 보낸다.
중국 상무부(MOFCOM) 공고도 함께 수집한다.

## 소스
| id 접두사 | 소스 | 내용 |
|---|---|---|
| `us` | Federal Register API | BIS가 관보에 게재한 규칙·고시·제재 명령 (Entity List 등) |
| `bis` | bis.gov `/news-updates` | BIS 웹사이트 보도자료·뉴스 (관보에 안 올라오는 발표, 집행·합의 소식 포함) |
| `cn` | mofcom.gov.cn | 중국 상무부 政策发布(상무부 공고: 수출통제·반덤핑·반제재 결정 등)와 新闻发言人谈话(대변인 문답). 제목은 중문 원문 |

`bis` 소스는 페이지에 내장된 `__NEXT_DATA__` JSON을 읽고, `cn` 소스는 칼럼 페이지의 `queryData`로 MOFCOM의 목록 API를 호출한다. 사이트 구조가 바뀌어 파싱에
실패하면 워크플로가 실패로 표시된다(다른 소스는 계속 처리됨).

## 동작
- GitHub Actions가 매시 17분에 `python -m src.watch` 실행
- `state/seen.json`에 없는 공고만 알림 → 목록을 갱신해 자동 커밋
- 소스별 최초 실행(해당 접두사 기록이 state에 없음)은 알림 없이 현재 목록만 기록

## 알림
설정된 채널 모두로 보낸다. 한 채널이 실패해도 나머지는 계속 보낸다.

**GitHub Issue (기본, 추가 설정 불필요)** — 새 공고마다 이슈를 만들고 소유자를 Assignee로
지정한다. GitHub 모바일 앱의 Inbox/푸시로 알림이 온다.
- 앱에서 푸시 알림을 켜 둔다(Settings → Notifications).
- 다른 사람에게 배정하려면 Settings → Variables → Actions 에 `NOTIFY_ASSIGNEE` 등록.
- 이슈에는 소스별 라벨(`us-commerce-bis`, `bis-website`)이 붙는다.

**텔레그램 (선택)** — Settings → Secrets and variables → Actions 에 등록:
`TELEGRAM_BOT_TOKEN`(@BotFather 발급), `TELEGRAM_CHAT_ID`.

채널이 없거나 `--dry-run` 이면 로그(stdout)에만 출력한다.
전송에 실패한 공고는 `state/seen.json`에 기록하지 않아 다음 실행에서 재시도한다.

## 로컬 테스트
```bash
python -m src.watch --dry-run   # 전송/상태 저장 없이 출력만
```

## 소스 추가
`src/sources/` 에 `fetch()` 가 아래 키를 가진 dict 리스트를 반환하는 모듈을 만들고
`src/watch.py` 의 `SOURCES` 에 `(id 접두사, fetch)` 로 등록한다: `id, source, title, type, date, url, summary`.
감시 기관은 `src/sources/us_commerce.py` 의 `AGENCIES` 로 조정한다.
