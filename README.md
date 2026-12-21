# 3uFPSync

## 간편 설치 (Windows / macOS)

운영체제에 맞는 [Windows용 ZIP](https://github.com/kes158/3uFPSync/releases/latest/download/3uFPSync-Windows.zip) 또는 [macOS용 ZIP](https://github.com/kes158/3uFPSync/releases/latest/download/3uFPSync-macOS.zip)을 내려받아 **전체 폴더의 압축을 풉니다.** 아이폰의 잠금을 해제하고 USB로 연결한 다음, 아이폰에 "이 컴퓨터를 신뢰"가 표시되면 승인하세요.

- **Windows:** 먼저 [Windows용 iTunes](https://www.apple.com/itunes/download/win64)를 설치하세요. 아이폰 연결에 필요한 Apple Mobile Device Service가 함께 설치됩니다. 압축을 푼 폴더에서 `install-windows.cmd`를 더블클릭하면 필요한 경우 `winget`으로 Python 3.13을 설치한 뒤, 같은 창에서 의존성 설치와 `run.py` 실행까지 진행합니다.
- **macOS:** 압축을 푼 폴더에서 `install-macos.command`를 더블클릭하세요. Homebrew가 없다면 안내 후 [공식 설치 프로그램](https://brew.sh/)을 실행하고, Python 3.13도 없다면 이어서 설치합니다. 설치 과정에서 Mac 암호 입력이나 확인을 요청할 수 있습니다. macOS가 내려받은 스크립트를 차단하면 Finder에서 파일을 오른쪽 클릭한 뒤 **열기**를 선택하세요.

이 방식은 컴퓨터와 기기 연결이 필요합니다. GitHub에서 방문자의 아이폰을 직접 제어할 수는 없습니다. 운영체제의 설치 확인 창과 아이폰의 신뢰 요청도 직접 승인해야 합니다. 포함된 IPA는 수정된 바이너리이며, 모든 기기에서 작동한다고 보장할 수 없습니다. 스크립트는 기기 식별 정보와 FairPlay 등록 데이터를 선택한 인증 서버로 전송하고, 동기화 데이터를 `artifacts/`에 저장합니다. **이 폴더는 다른 사람에게 공유하지 마세요.** LocalDevVPN이 이미 설치되어 있으면 `run.py`는 설치 단계를 건너뜁니다.

기본 인증 서버는 [3uFPSync-iOS](https://github.com/soci-art/3uFPSync-iOS)의 구현을 참고한 `aid.aidserv.cn`입니다. 기존 3uTools 서버가 HTTP 504를 반환할 때도 별도로 사용할 수 있습니다. aid 요청은 **암호화되지 않은 HTTP**로 전송되며, 기기 UDID와 FairPlay 인증서가 요청에 포함됩니다. 이 서버의 가용성과 기기별 설치 성공은 보장되지 않습니다. 기존 서버를 사용하려면 `run.py --provider threeu`를 실행하세요.

특정 기기를 지정하려면 터미널에서 실행 파일의 첫 번째 인수로 UDID를 전달하세요. Windows는 `install-windows.cmd <UDID>`, macOS는 `./install-macos.command <UDID>`입니다.
USB나 Wi-Fi로 발견된 기기가 여러 대면 이름, 연결 방식, UDID가 번호 목록으로 표시됩니다. 같은 기기가 USB와 Wi-Fi에 모두 나타나면 한 번만 표시합니다. 설치할 기기의 번호를 입력하면 해당 기기로 진행합니다. 한 대만 발견되면 자동으로 선택하며, UDID를 인수로 전달한 경우에는 목록을 표시하지 않습니다. Wi-Fi 기기가 보이려면 컴퓨터의 기기 연결 서비스에서 해당 기기를 먼저 발견할 수 있어야 합니다.

릴리즈 담당자 안내: `v*` 태그를 푸시하면 `.github/workflows/release.yml`이 두 실행기와 IPA를 각각 ZIP으로 묶어 하나의 GitHub Release에 올립니다. 기존 태그에 대해서는 워크플로를 수동으로 다시 실행할 수도 있습니다.

이 프로젝트는 3uTools의 기기 등록 및 AirFair 동기화 서비스를 재사용합니다. `afsync.rq`를 역공학하는 대신, 기기에 맞게 다시 개인화한 IPA를 iOS 기기로 옮겨 LocalDevVPN처럼 App Store에서 내려간 앱을 계속 설치할 수 있도록 하는 것이 목표입니다.

## 파일 구성

- `run.py`: 동기화와 설치를 수행하는 스크립트
- `requirements.txt`: Python 의존성 목록
- `apps/LocalDevVPN_1.3.0.c1f2.ipa`: 다시 개인화한 테스트용 IPA (`c1f2` 자격 증명, `Runner.app` 선택자 `e3cfae50`/`00000002`, 구매자 이름 `Anonymous`)
- 역공학 결과, ATC 조사 스크립트, lldb 도구는 이 저장소에 포함하지 않고 같은 상위 폴더의 `../3uFairPlaySyncResearch/`에 보관합니다.
- 로컬 작업 데이터인 `.venv/`와 `artifacts/`는 Git 추적에서 제외하며 저장소에 포함하지 않습니다.

## 수동 설치 준비

Python 3.10 이상이 필요하며, Python 3.13에서 시험했습니다. 아래 명령은 macOS 터미널 기준입니다. Windows에서는 위의 간편 설치 방법을 사용하세요.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 수동 실행

기기 UDID는 생략할 수 있습니다. 생략하면 발견된 기기가 한 대일 때 자동으로 선택하고, 여러 대일 때는 번호 목록을 표시합니다.

```sh
python run.py [UDID]
```

UDID는 하이픈이 포함된 형식이나 24자리 16진수 형식을 사용할 수 있습니다. 3uTools 클라우드 요청을 보낼 때는 하이픈을 제거합니다.

## `c1f2` 자격 증명과 다시 개인화한 IPA

`c1f2`는 16바이트(16진수 32자리) FairPlay 계정 자격 증명을 가리키는 약칭입니다.

```text
credential: c1f2fa8a9545286ebdc7dc59efc4ca3e
```

3uTools가 사용하는 자격 증명입니다. 이 값으로 `Runner.app`의 SINF를 해독할 수 있으며, 그 안에는 기기 키백에 맞는 다음 선택자가 들어 있습니다.

```text
user = e3cfae50
key  = 00000002
```

LocalDevVPN의 원래 SINF는 `user=<redacted>`, `key=0000000a` 선택자(`bd9f` 키백 항목)를 사용했습니다. `apps/LocalDevVPN_1.3.0.c1f2.ipa`는 메인 `LocalDevVPN.app`과 그 안의 `TunnelProv.appex`에 있는 SINF를 다시 개인화해 만든 파일입니다. `priv` 레코드를 풀어 `c1f2`로 다시 감싸면서 비공개 작업 키, 권한, 암호화된 페이지는 유지했습니다. 외부에 보이는 선택자는 `e3cfae50`/`00000002`로 바꾸고 구매자 이름은 `Anonymous`로 설정했습니다.

자격 증명만으로는 충분하지 않습니다. 선택자 쌍이 기기의 FairPlay 키백 항목과 일치해야 하며, 일치하지 않으면 "does not have a matching key in the FairPlay keybag" 오류로 설치가 실패합니다. 다시 개인화하는 과정에서 바깥쪽 SINF의 `sign` 블롭은 변경하지 않았습니다. 시험 기기에서는 선택자가 키백 항목과 일치할 때 설치와 실행에 성공했으므로, 이 경로에서는 변경되지 않은 블롭이 거부되지 않았습니다.

## `libidm` 심볼

`/Applications/3uTools.app/Contents/Frameworks/libidm.1.0.0.dylib` (arm64,
unstripped C++):

```text
0x4c368  get_auth_server_data(const char*, PackType*, PackType**, vector<string>&)
0x4c81c  get_step_2_data(const char*, const char*, unsigned&, bin_t&, vector<string>&)
0x4c958  get_step_2_data_ex(const char*, unsigned&, bin_t&)
0x4ca68  send_step_3_data(const char*, int, int, unsigned, const char*, ...)
0x4cd2c  auth(void*, string&, string&, bool&, int)
0x4d1f4  sync_new(void*, sync_t_private*&, const char*, bool)
0x4d384  sync_send_requesting_sync(...)
```

## 호출 흐름

`/Applications/3uTools.app/Contents/MacOS/3uTools`의 `0x1023fecc`에 있는 `CDeviceI4app::check_auth_state(bool,bool)`에서 시작합니다.

```text
QStaticManager::getUrlAuth(int)
  -> https://a1-s.3u.com?pc_vs=9.01.010
     또는 https://a2-s.3u.com?pc_vs=9.01.010
auth(device, server, numbers, ok, 12)
  -> sync_new(..., "auth", true)
  -> sync_send_requesting_sync(..., server, ...)
       읽기 /AirFair/sync/afsync.rq
       읽기 /AirFair/sync/afsync.rq.sig
  -> send_step_3_data(server, ...)
       -> get_auth_server_data(server, ...)   // 패킷/CRC 해석, HTTP 아님
       쓰기 /AirFair/sync/afsync.rs
       쓰기 /AirFair/sync/afsync.rs.sig
  -> send_FinishedSyncingMetadata()
-> CDeviceI4app::get_auth_file_flag(...)
     auth/serial/productiondate/region/modelnumber/udid로 3utools.acc 생성
```

`get_auth_server_data`가 **HTTP 요청을 수행하는 단계**입니다. 호출 지점에서 `curl_easy_init`(스텁 `0x82520`), `curl_easy_setopt`(`0x82538`), `curl_easy_perform`(`0x8252c`)을 사용합니다. `get_step_2_data`가 만든 바이너리 `PackType`을 서버 URL로 POST한 뒤 응답을 해석합니다. 따라서 3uTools 등록 엔드포인트는 다음과 같습니다.

```text
https://a1-s.3u.com?pc_vs=9.01.010
https://a2-s.3u.com?pc_vs=9.01.010
```

`a1`과 `a2` 중 어느 서버를 쓸지는 `QStaticManager::getUrlAuth(int)`가 결정합니다. 이 주소에 GET 요청을 보내면 본문이 없는 HTTP 200 응답이 오고, 빈 POST 요청에는 `400 data err`가 반환됩니다. 요청 본문에는 일반 폼 데이터가 아닌 `PackType` 패킷이 들어갑니다.

`send_requesting_sync`는 ATC의 `RequestingSync` plist를 만듭니다. lldb로 실행 중 캡처한 정확한 구조는 아래에 기록했습니다. 해당 필드는 `Params.Dataclasses`, `Params.DataclassAnchors`와 함께 `Params.HostInfo` 안에 있습니다.

실제 동기화 서비스는 **`com.apple.atc`**입니다. `/AirFair/sync/afsync.rq`, `afsync.rq.sig`, `afsync.rs`, `afsync.rs.sig` 파일에는 AFC로 접근합니다.

`QDialogFreeFish`는 별도의 3uTools 웹 로그인/FreeFish 흐름입니다. `getAuthData()`는 `getI4WorkPath()/FreeFishAuth.json`을 읽고 `authUrl`, `userAuth`, `shopName` 등을 해석한 뒤 인증 웹페이지를 엽니다. 이 흐름은 기기의 AirFair 동기화 경로와 관계없습니다.

## 기기 인증 문서 (로컬 파일, 저장소에 미포함)

이전 기기 세션의 `/iTunes_Control/iTunes/3utools.acc`는 다음 형식이었습니다. 기기 고유 식별 정보는 가렸습니다.

```text
adate          <REDACTED>
auth           1,2,3,4,5,7,10,14,19,32,36
cid            200200
modelnumber    <REDACTED>
pcguid         <REDACTED_PCGUID>
productiondate <REDACTED>
region         <REDACTED>
serial         <REDACTED_SERIAL>
udid           <REDACTED_OLD_UDID>
```

여기서 중요한 부분은 인증 코드 목록의 형식입니다. 동기화에 성공하면 기기가 이 값들을 갱신합니다.

## `pymobiledevice3` / ATC 확인 결과

`.venv/`에 `pymobiledevice3 11.77.0`을 설치했습니다. `usbmux list`에서 네트워크 기기가 확인됩니다.

```text
UDID <DEVICE_UDID>  iPhone18,2  iOS 27.0
```

`../3uFairPlaySyncResearch/scripts/atc_probe.py`는 `com.apple.atc`에 연결해 최소한의 `RequestingSync`를 보내고 다음 기기 기능 정보를 받습니다.

```text
{'Command': 'Capabilities',
 'Params': {'GrappaSupportInfo': {'version': 1, 'deviceType': 0, 'protocolVersion': 1}},
 'Type': 0, 'Session': 0, 'Id': 5}
```

ATC는 길이 필드를 리틀 엔디언으로 인코딩합니다(`recv_plist(endianity="<")`). 처음에는 이 점이 문제였습니다. `send_plist`의 기본값은 빅 엔디언이어서 기기가 앞서 보낸 명령을 무시했습니다.

모든 AirFair 패킷은 같은 구조를 사용합니다.

```text
u32 magic      0x35467891
u16 type       예: 요청 0x64d2, 응답 0x64cb
u16 crc16      CRC-16/XMODEM = binascii.crc_hqx(payload, 0) (run_sync.py에 구현)
u32 payload_len
bytes payload
```

2단계(`get_step_2_data`):

```text
요청  유형 0x64d2, 페이로드 = u32(24) + ASCII "<DEVICE_UDID_HEX>"
응답  유형 0x64cb, 페이로드 = u32(value) + u32(84) + 84바이트 Grappa
```

2단계에서 `https://a2-s.3u.com?pc_vs=9.01.010`으로 POST하면 `Set-Cookie: asi=0|1`도 반환됩니다. 3단계를 위해 `requests.Session`의 쿠키를 유지해야 합니다.

## Keybag만 요청하는 `RequestingSync`

`run.py`는 Keybag 데이터 클래스만 요청합니다.

```text
Command = "RequestingSync"
Session = 1 (정수)
Params = {
  HostInfo = {
    SyncHostName       = "pc"
    SyncedDataclasses  = []
    Version            = "12.6.0.100"
    Grappa             = <84-byte step-2 response Grappa>
    LibraryID          = "5AC547BA5322B210"
  }
  Dataclasses       = ["Keybag"]
  DataclassAnchors  = {}
}
```

이 설정은 AirFair `rq` 생성을 유도하는 것으로 확인된 Keybag 전용 구성입니다. 기기는 `SyncAllowed`, `ReadyForSync`, `Params.DeviceInfo.Grappa`로 응답합니다.

ATC 서비스 연결을 유지하는 동안 AFC의 `/AirFair/sync`에는 다음 파일이 생깁니다.

```text
afsync.rq      718 bytes
afsync.rq.sig   21 bytes
```

(동기화를 완료하지 않고 ATC 연결을 닫으면 이 파일들은 사라집니다.)

## `libidm` 3단계 (`send_step_3_data`)

`auth`는 lockdownd의 `com.apple.mobile.iTunes` 도메인에서 FairPlay 값인 `FairPlayCertificate`(2827바이트), `FairPlayDeviceType`(358), `KeyTypeSupportVersion`(1004)을 읽습니다.

3단계 요청 유형은 `0x64cc`이며 페이로드는 다음과 같습니다.

```text
u32 FairPlayDeviceType
u32 KeyTypeSupportVersion
u32 step-2 response value
u32 len(udid_bytes); udid_bytes     # string_to_byte: 24자리 16진수 UDID -> 12바이트
u32 len(cert); cert
u32 len(ready_grappa); ready_grappa # ReadyForSync Params.DeviceInfo.Grappa
u32 len(afsync.rq); afsync.rq
u32 len(afsync.rq.sig); afsync.rq.sig
```

같은 URL과 세션으로 HTTP POST를 보냅니다. 응답은 다음과 같이 처리합니다.

- byte[4] == `0xcd`: 성공. 페이로드는 `u32 rs_len + rs`, `u32 sig_len + sig`, `u32 numbers_len + numbers`입니다.
- byte[4] == `0xcf`: 오류 메시지 문자열(`u32 len + chars`)입니다.
- byte[4] == `0xc9`: 오류 코드는 byte[5]입니다.

성공하면 `auth`가 AFC를 통해 `/AirFair/sync/`에 `afsync.rs`와 `afsync.rs.sig`를 기록한 다음, ATC에 다음 명령을 보냅니다.

```text
Command = "FinishedSyncingMetadata"
Session = 1
Params = {
  SyncTypes        = {"VoiceMemo": 1, "Ringtone": 1, "Media": 1}
  DataclassAnchors = {"Data": "0", "Book": "0", "Media": "0"}
}
```

이후 plist 응답 하나를 받습니다. `numbers`는 `3utools.acc`에 사용되는 인증 코드 목록입니다. 기존 파일에는 `1,2,3,4,5,7,10,14,19,32,36`이 들어 있었습니다.

## 스크립트

- `run.py`: 2단계 → `RequestingSync` → AFC 읽기 → 3단계 → AFC 쓰기 → `FinishedSyncingMetadata`의 전체 흐름을 수행합니다. LocalDevVPN이 설치되어 있지 않다면 `apps/LocalDevVPN_1.3.0.c1f2.ipa`를 설치하고, 작업 데이터를 `artifacts/`에 저장합니다.
- 디버그 조사 스크립트와 lldb 도구는 `../3uFairPlaySyncResearch/scripts/`로 옮겼습니다.

## 실행 결과

- `run.py`가 `ReadyForSync` → `afsync.rq`/`.sig` → 3단계 `0x64cd`(`afsync.rs` 5901바이트, `.sig` 21바이트, 인증 코드 `1,2,3,4,5,7,10,14,19,32,36`) → `FinishedSyncingMetadata` → `SyncFinished`까지 완료했습니다.
- 기기가 현재 UDID와 해당 인증 목록으로 `/iTunes_Control/iTunes/3utools.acc`를 직접 갱신했습니다. 로컬 사본은 Git 추적에서 제외했습니다.
- 앱을 삭제한 뒤 다시 설치하는 방식으로 신규 설치를 확인했습니다.
  ```sh
  pymobiledevice3 apps uninstall --udid "<YOUR-DEVICE-UDID>" com.jkcoxson.LocalDevVPN
  pymobiledevice3 apps install --udid "<YOUR-DEVICE-UDID>" apps/LocalDevVPN_1.3.0.c1f2.ipa
  pymobiledevice3 developer dvt launch --udid "<YOUR-DEVICE-UDID>" com.jkcoxson.LocalDevVPN
  ```
  시험 기기에서는 설치에 성공했고 앱이 실행됐습니다.

## 참고한 프로젝트

- [fairplay-decrypt](https://github.com/EthanArbuckle/fairplay-decrypt) (GPL-3.0): FairPlay 자격 증명 추출, SINF 해석, SUPF 페이지 키 도출에 참고했습니다.
- [unfairplay](https://github.com/DrWhax/unfairplay) (MIT): FairPlay SIDB/계정 클래스 및 SINF 복구 연구와 구현에 참고했습니다.
