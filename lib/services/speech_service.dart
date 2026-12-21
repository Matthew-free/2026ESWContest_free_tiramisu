import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

import 'cry_translator.dart';

/// 휴대폰의 기본 음성 엔진(안드로이드 TextToSpeech, iOS AVSpeechSynthesizer)으로
/// 결과를 소리 내어 읽어 준다. 화면을 보기 어려운 양육자를 위한 기능.
///
/// 외부 패키지 없이 MethodChannel 'tiramisu/tts' 로 네이티브 코드를 부른다
/// (android MainActivity.kt, ios AppDelegate.swift).
class SpeechService {
  static const _channel = MethodChannel('tiramisu/tts');

  /// 테스트에서 실제 음성 대신 문장을 받아볼 수 있게 바꿔 끼우는 함수.
  @visibleForTesting
  static Future<void> Function(String text)? debugSpeakOverride;

  static Future<void> speak(String text) async {
    final override = debugSpeakOverride;
    if (override != null) return override(text);
    try {
      await _channel.invokeMethod('speak', {'text': text, 'lang': 'ko-KR'});
    } on MissingPluginException {
      // 웹·데스크톱 등 네이티브 코드가 없는 환경: 조용히 넘어간다.
    } on PlatformException {
      // 음성 엔진이 없거나 한국어 음성이 설치되지 않은 기기.
    }
  }

  static Future<void> stop() async {
    try {
      await _channel.invokeMethod('stop');
    } on MissingPluginException {
      // 무시
    } on PlatformException {
      // 무시
    }
  }

  static const _maybe = {
    'Neh': '배가 고플 수 있어요.',
    'Owh': '졸릴 수 있어요.',
    'Heh': '기저귀나 온도가 불편할 수 있어요.',
    'Eair': '배에 가스가 찼을 수 있어요.',
    'Eh': '트림이 필요할 수 있어요.',
  };
  static const _check = {
    'Neh': '수유',
    'Owh': '재우기',
    'Heh': '기저귀',
    'Eair': '배 마사지',
    'Eh': '트림',
  };

  /// 울음 알림 문장. 짧게: 울음 감지 + 기기 판단 + 먼저 확인할 것 하나.
  /// [deviceSound]는 기기 태그, [firstCheck]는 추천 1순위 태그.
  static String cryAnnouncement(String deviceSound, {String? firstCheck}) {
    final b = StringBuffer('아기가 울고 있어요.');
    final maybe = _maybe[CryTranslator.translate(deviceSound).sound];
    if (maybe != null) b.write(' $maybe');
    final check = _check[firstCheck];
    if (check != null) b.write(' 먼저 $check부터 확인해 보세요.');
    return b.toString();
  }
}
