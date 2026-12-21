import '../models/baby_cry_data.dart';

/// 그래프용 집계 (테스트 가능하도록 순수 함수).
class CryStats {
  /// 최근 24시간 울음을 시각(0~23시)별로 센다.
  static List<int> byHour(List<BabyCryData> history, DateTime now) {
    final out = List<int>.filled(24, 0);
    final from = now.subtract(const Duration(hours: 24));
    for (final e in history) {
      if (e.timestamp.isAfter(from) && !e.timestamp.isAfter(now)) {
        out[e.timestamp.hour]++;
      }
    }
    return out;
  }

  /// 오늘 포함 최근 7일을 날짜별로 센다 (마지막 칸이 오늘).
  static List<int> byDay(List<BabyCryData> history, DateTime now) {
    final out = List<int>.filled(7, 0);
    final today = DateTime(now.year, now.month, now.day);
    for (final e in history) {
      final d = DateTime(e.timestamp.year, e.timestamp.month, e.timestamp.day);
      final diff = today.difference(d).inDays;
      if (diff >= 0 && diff < 7) out[6 - diff]++;
    }
    return out;
  }

  static int peakHour(List<int> byHour) {
    var best = 0;
    for (var h = 1; h < byHour.length; h++) {
      if (byHour[h] > byHour[best]) best = h;
    }
    return best;
  }
}
