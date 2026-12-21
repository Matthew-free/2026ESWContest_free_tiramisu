import 'package:baby_cry_translator/models/baby_cry_data.dart';
import 'package:baby_cry_translator/models/care_log.dart';
import 'package:baby_cry_translator/services/cry_stats.dart';
import 'package:baby_cry_translator/services/care_advisor.dart';
import 'package:baby_cry_translator/services/speech_service.dart';
import 'package:flutter_test/flutter_test.dart';

BabyCryData cry(DateTime t, [String s = 'Neh']) => BabyCryData(
      deviceId: 'BABY_MONITOR_01',
      timestamp: t,
      detectedSound: s,
      confidenceScore: 0.9,
      decibelLevel: 70,
    );

void main() {
  final now = DateTime(2026, 12, 21, 15, 0);

  group('CareAdvisor', () {
    test('수유 후 3시간이 지나면 배고픔이 1순위', () {
      final s = CareAdvisor.suggest(now: now, log: [
        CareEvent(CareType.feed, now.subtract(const Duration(hours: 3))),
        CareEvent(CareType.diaper, now.subtract(const Duration(minutes: 20))),
        CareEvent(CareType.sleep, now.subtract(const Duration(minutes: 30))),
      ]);
      expect(s.first.sound, 'Neh');
      expect(s.first.reason, contains('3시간'));
    });

    test('수유 직후 트림 기록이 없으면 트림이 1순위', () {
      final s = CareAdvisor.suggest(now: now, log: [
        CareEvent(CareType.feed, now.subtract(const Duration(minutes: 15))),
        CareEvent(CareType.diaper, now.subtract(const Duration(minutes: 20))),
      ]);
      expect(s.first.sound, 'Eh');
    });

    test('수유 뒤 트림을 기록하면 트림 점수가 내려간다', () {
      final s = CareAdvisor.suggest(now: now, log: [
        CareEvent(CareType.feed, now.subtract(const Duration(minutes: 15))),
        CareEvent(CareType.burp, now.subtract(const Duration(minutes: 5))),
      ]);
      expect(s.firstWhere((e) => e.sound == 'Eh').score, lessThan(0.2));
    });

    test('기기 판단은 작은 가산점만 준다', () {
      final base = CareAdvisor.suggest(now: now, log: const []);
      final withDevice =
          CareAdvisor.suggest(now: now, log: const [], deviceSound: 'Eair');
      final a = base.firstWhere((e) => e.sound == 'Eair').score;
      final b = withDevice.firstWhere((e) => e.sound == 'Eair').score;
      expect(b - a, closeTo(CareAdvisor.deviceBonus, 1e-9));
      expect(withDevice.length, 5);
    });

    test('미래 시각 기록은 무시한다', () {
      final s = CareAdvisor.suggest(now: now, log: [
        CareEvent(CareType.feed, now.add(const Duration(hours: 1))),
      ]);
      expect(s.firstWhere((e) => e.sound == 'Neh').reason, '수유 기록이 없어요');
    });
  });

  group('SpeechService', () {
    test('울음 안내 문장', () {
      expect(SpeechService.cryAnnouncement('Neh', firstCheck: 'Eh'),
          '아기가 울고 있어요. 배가 고플 수 있어요. 먼저 트림부터 확인해 보세요.');
      expect(SpeechService.cryAnnouncement('babble'), '아기가 울고 있어요.');
    });
  });

  group('CryStats', () {
    test('24시간 시간대별, 7일 날짜별 집계', () {
      final h = [
        cry(now.subtract(const Duration(hours: 1))), // 14시
        cry(now.subtract(const Duration(minutes: 70))), // 13시
        cry(now.subtract(const Duration(minutes: 50))), // 14시
        cry(now.subtract(const Duration(days: 2))), // 24시간 밖
      ];
      final byHour = CryStats.byHour(h, now);
      expect(byHour[14], 2);
      expect(byHour[13], 1);
      expect(byHour.reduce((a, b) => a + b), 3);
      expect(CryStats.peakHour(byHour), 14);
      final byDay = CryStats.byDay(h, now);
      expect(byDay[6], 3);
      expect(byDay[4], 1);
    });
  });

  group('BabyCryData 실제 원인', () {
    test('JSON 왕복', () {
      final d = cry(now).withConfirmed('Owh');
      final back = BabyCryData.fromJson(d.toJson());
      expect(back.confirmedSound, 'Owh');
      expect(cry(now).toJson().containsKey('confirmed_sound'), false);
    });
  });
}
