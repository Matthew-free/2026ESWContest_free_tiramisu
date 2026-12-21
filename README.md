# 아기 언어 번역기 앱 (팀 티라미수) 🍼

XIAO ESP32S3 Sense 기반 아기 울음 감지 기기와 연동되는 **Android & iOS 앱**입니다.
던스턴 베이비 랭귀지(Dunstan Baby Language) 5대 울음 규칙을 기반으로,
기기가 분류한 아기 울음의 원인을 부모가 **원격으로** 확인할 수 있습니다.

## 주요 기능

| 기능 | 설명 |
|---|---|
| 실시간 번역 | 배고픔(Neh)·졸림(Owh)·불편함(Heh)·복부가스(Eair)·트림(Eh) 5대 상태 + 행동 팁 |
| 원격 확인 (MQTT) | ESP32 → MQTT 브로커 → 앱. 외출 중에도 아기 상태 확인 가능 |
| Wi-Fi 직접 연결 | 같은 네트워크에서 기기 WebSocket 서버(포트 81)에 직접 연결 |
| 접근성 알림 | 청각장애 부모를 위한 **진동 + 화면 색상 플래시** 알림 |
| 울음 기록 | 오늘의 카테고리별 통계 + 시간순 이벤트 목록 (로컬 저장, 최대 200건) |
| 울음 패턴 그래프 | 최근 24시간(시간대별)·7일(날짜별) 울음 횟수 막대그래프 |
| 먼저 확인할 순서 | 수유·기저귀·재우기·트림 기록 + 기기 판단으로 확인 순서 추천 |
| 음성 안내 | 울음 감지 시 휴대폰 기본 음성으로 "무엇부터 확인할지" 읽어 줌 (시각장애 양육자) |
| 실제 원인 표시 | 달래 본 뒤 실제 원인을 눌러 두면 우리 집 아기 학습 데이터가 됨 (JSON 내보내기) |
| 데모 모드 | 기기 없이 샌드박스 버튼으로 전체 기능 체험 |
| 분석 민감도 | 신뢰도 임계값 슬라이더 — 이 값 이상일 때만 알림·기록 |

## 실행 방법

```bash
flutter pub get
flutter run          # 연결된 기기/시뮬레이터에서 실행
```

- Android 빌드: `flutter build apk`
- iOS 빌드: `flutter build ios` (Xcode 서명 필요)

처음 실행하면 **데모 모드**로 시작합니다. 홈 화면 하단 샌드박스 버튼으로
울음 이벤트를 발생시켜 번역·진동·플래시·기록 기능을 바로 확인할 수 있습니다.

## 프로젝트 구조

```
lib/
├── main.dart                      # 앱 진입점 + 하단 탭 내비게이션
├── theme.dart                     # 따뜻한 톤 디자인 토큰
├── models/
│   ├── baby_cry_data.dart         # 하드웨어 JSON 패킷 모델 (+ 실제 원인 표시)
│   └── care_log.dart              # 돌봄 기록 (수유/기저귀/재우기/트림)
├── services/
│   ├── cry_translator.dart        # 던스턴 5대 규칙 번역기
│   ├── connection_service.dart    # MQTT / WebSocket / 데모 수신 서비스
│   ├── app_settings.dart          # 설정 (연결 방식, 브로커, 알림)
│   ├── app_state.dart             # 전역 상태 + 기록 저장 + 접근성 알림
│   ├── care_advisor.dart          # 돌봄 기록 기반 확인 순서 추천
│   └── speech_service.dart        # 음성 안내 (네이티브 TTS, 패키지 없음)
└── screens/
    ├── home_screen.dart           # 실시간 상태 (펄스 비주얼라이저 + 번역 카드)
    ├── history_screen.dart        # 울음 기록 + 오늘의 통계 + 패턴 그래프
    └── settings_screen.dart       # 연결/알림/민감도 설정
firmware/baby_cry_firmware/       # XIAO ESP32S3 펌웨어 (기기 안 신경망 포함)
ml/                               # 울음 판별 모델 학습·검증 스크립트
```

## ESP32 연동 규격

### 데이터 패킷 (JSON)

ESP32가 울음을 분류할 때마다 아래 JSON을 전송합니다:

```json
{
  "device_id": "BABY_MONITOR_01",
  "timestamp": "2026-07-14T14:15:00Z",
  "detected_sound": "Neh",
  "confidence_score": 0.92,
  "decibel_level": 65
}
```

- `detected_sound`: `Neh` | `Owh` | `Heh` | `Eair` | `Eh` | `Unknown`
- `confidence_score`: 0.0 ~ 1.0
- `decibel_level`: 정수 (dB)

### 방법 1 — MQTT (원격 확인, 권장)

- 기본 브로커: `broker.hivemq.com:1883` (프로토타입용 공개 브로커, 설정에서 변경 가능)
- 발행 토픽: `tiramisu/babycry/{device_id}` (예: `tiramisu/babycry/BABY_MONITOR_01`)
- 앱이 같은 토픽을 구독하여 어디서든 수신

⚠️ 공개 브로커는 누구나 볼 수 있으므로 시연용입니다. 실제 서비스에서는
인증이 있는 자체 브로커(Mosquitto, EMQX 등)를 사용하세요.

### 방법 2 — WebSocket (같은 Wi-Fi)

- ESP32에서 WebSocket 서버 실행 (권장 포트 81)
- 앱 설정에서 `ws://<기기 IP>:81` 입력

### ESP32 펌웨어 (v3)

[`firmware/baby_cry_firmware/`](firmware/baby_cry_firmware/) 폴더를 Arduino IDE로 엽니다.

1. `secrets.h.example`을 `secrets.h`로 복사하고 와이파이 이름·비밀번호를 적습니다.
   (`secrets.h`는 `.gitignore`에 있어 GitHub에 올라가지 않습니다.)
2. 보드: `XIAO_ESP32S3`, PSRAM: `OPI PSRAM`
3. 업로드 후 시리얼 모니터에서 `[신경망] 울음 확률 ..% (추론 .. us)`를 확인합니다.

**동작 순서:** 마이크(16kHz) → 512샘플마다 멜 밴드 24개 + 음색·음높이 4개 계산 → 2초(62프레임) 특징 84개 →
작은 신경망 3개(84→64→1, 합쳐 약 66KB) 평균으로 울음 확률 계산 → 0.6 이상일 때만 던스턴 5분류(규칙)를 OLED·MQTT로 보냅니다.

### 울음 판별 성능 (공개 데이터, 5겹 교차검증)

| | v1 (규칙만) | v2 | v2.1 | **v3** |
|---|---|---|---|---|
| 울음 감지 | 91% | 97.2% | 96.6% | **97.6%** |
| 울음 아닌 소리 착각 (ESC-50) | 85.5% | 4.4% | 3.8% | **2.8%** |
| 다른 출처 울음 감지 (ESC-50 아기 울음) | – | – | 65.0% | **70.7%** |
| 말소리 착각 (FSDD) | – | 32.8%* | 0.8% | **0.7%** |
| 생활 소음 착각 (따로 떼어 둔 녹음) | – | 6.2% | 2.5% | 2.5% |

\* v2는 말소리를 학습하지 않아, 학습에 안 쓴 데이터로 잰 값입니다.
v3 변경점: donateacry 원본 업로드 671개 녹음(새 아기·새 휴대폰)을 울음 데이터에 추가, 특징 50→84개
(밴드별 시간 변화, 스펙트럼 평탄도, 주 주파수, 피크 세기, 고역 비율), 신경망 3개 앙상블, 판정 기준 0.6.

던스턴 5종 분류는 공개 데이터(donateacry 정제본+원본 891개 녹음, 아기 374명)로 특징 198개와
모델 7가지(로지스틱·SVM·랜덤포레스트·부스팅 등)를 아기 단위 교차검증으로 시험해도 균형 정확도 20~23%
(찍기 20%), 배고픔 vs 나머지 AUC 0.55로 우연 수준이라 (`ml/five_*.py`), 앱은 **돌봄 기록으로 확인 순서를 정하고 기기 판단은 작은 가산점만** 줍니다.
앱에서 모은 "실제 원인" 데이터로 다시 학습하는 것이 다음 단계입니다.

### 모델 다시 학습하기 (`ml/`)

데이터는 저장소에 없으니 `ml/data/` 아래에 받아 둡니다:
[ESC-50](https://github.com/karolpiczak/ESC-50) → `data/esc50`,
[donateacry-corpus](https://github.com/gveres/donateacry-corpus) → `data/donateacry`,
[free-spoken-digit-dataset](https://github.com/Jakobovski/free-spoken-digit-dataset) → `data/fsdd`,
생활 소음 녹음(16kHz wav) → `data/home_noise/`.

```bash
cd ml
python3 build2.py && python3 build3.py && python3 build4.py   # 특징 만들기 (build4: 원본 업로드 울음 추가)
python3 train_v3.py 64 1e-3 3            # 교차검증(임계값별) + 최종 모델 (model_v3.npz)
python3 gen_header.py                    # firmware/.../cry_model_weights.h 생성
gcc -O2 -o test_host test_host.c -lm     # 기기용 C 코드가 파이썬과 같은 값을 내는지 확인
```

## 주의

본 제품은 의료기기가 아닌 **육아 보조기기**입니다. 평소와 다른 지속적인 울음,
발열, 호흡곤란 등의 증상이 보이면 반드시 의료기관 진료를 받아 주세요.
