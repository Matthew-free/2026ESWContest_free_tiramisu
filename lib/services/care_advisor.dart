import '../models/care_log.dart';

/// 울음 원인 추천 한 줄.
class CauseSuggestion {
  final String sound; // CryTranslator 태그 (Neh, Owh, Heh, Eh, Eair)
  final double score; // 0~1, 높을수록 먼저 확인
  final String reason; // 부모에게 보여줄 근거

  const CauseSuggestion(this.sound, this.score, this.reason);
}

/// 소리 분류(기기) + 돌봄 기록(앱)을 합쳐 "먼저 확인할 순서"를 정한다.
///
/// 기기의 5종 분류는 공개 데이터에서 정확도가 낮아(16%) 작은 가산점만 주고,
/// 마지막 수유·기저귀·재우기 시각 같은 상황 정보를 주로 쓴다.
/// 점수는 진단이 아니라 확인 순서를 정하기 위한 참고값이다.
class CareAdvisor {
  /// 기기가 고른 태그에 주는 가산점 (분류 정확도가 낮아 작게 둔다).
  static const deviceBonus = 0.15;

  static List<CauseSuggestion> suggest({
    required DateTime now,
    required List<CareEvent> log,
    String? deviceSound,
  }) {
    DateTime? last(CareType t) {
      DateTime? best;
      for (final e in log) {
        if (e.type == t && !e.time.isAfter(now)) {
          if (best == null || e.time.isAfter(best)) best = e.time;
        }
      }
      return best;
    }

    double ramp(double v, double start, double full) =>
        ((v - start) / (full - start)).clamp(0.0, 1.0);

    final out = <CauseSuggestion>[];

    // 배고픔: 마지막 수유 후 1.5시간부터 점수가 오르고 3시간이면 최대
    final feed = last(CareType.feed);
    if (feed == null) {
      out.add(const CauseSuggestion('Neh', 0.4, '수유 기록이 없어요'));
    } else {
      final h = now.difference(feed).inMinutes / 60;
      out.add(CauseSuggestion(
          'Neh', ramp(h, 1.5, 3.0), '마지막 수유 후 ${_fmt(now.difference(feed))}'));
    }

    // 졸림: 마지막으로 재운 뒤 깨어 있는 시간이 길수록
    final sleep = last(CareType.sleep);
    if (sleep == null) {
      out.add(const CauseSuggestion('Owh', 0.3, '재운 기록이 없어요'));
    } else {
      final h = now.difference(sleep).inMinutes / 60;
      out.add(CauseSuggestion(
          'Owh', ramp(h, 1.0, 2.5), '마지막으로 재운 지 ${_fmt(now.difference(sleep))}'));
    }

    // 불편함(기저귀): 마지막 교체 후 1.5시간부터
    final diaper = last(CareType.diaper);
    if (diaper == null) {
      out.add(const CauseSuggestion('Heh', 0.35, '기저귀 기록이 없어요'));
    } else {
      final h = now.difference(diaper).inMinutes / 60;
      out.add(CauseSuggestion('Heh', ramp(h, 1.5, 3.0),
          '기저귀 갈고 ${_fmt(now.difference(diaper))}'));
    }

    // 트림: 수유 후 40분 안이고 그 뒤로 트림 기록이 없으면 높게
    final burp = last(CareType.burp);
    if (feed != null &&
        now.difference(feed).inMinutes <= 40 &&
        (burp == null || burp.isBefore(feed))) {
      out.add(const CauseSuggestion('Eh', 0.8, '수유 직후인데 트림 기록이 없어요'));
    } else {
      out.add(const CauseSuggestion('Eh', 0.1, '최근 수유 직후가 아니에요'));
    }

    // 배 아픔(가스): 상황 정보로 알기 어려워 기본값만
    out.add(const CauseSuggestion('Eair', 0.2, '다른 원인을 확인한 뒤에도 울면 살펴보세요'));

    final ranked = [
      for (final s in out)
        if (s.sound == deviceSound)
          CauseSuggestion(s.sound, (s.score + deviceBonus).clamp(0.0, 1.0),
              '${s.reason} · 기기도 이 소리로 판단')
        else
          s,
    ]..sort((a, b) => b.score.compareTo(a.score));
    return ranked;
  }

  static String _fmt(Duration d) {
    final h = d.inHours;
    final m = d.inMinutes % 60;
    if (h == 0) return '$m분';
    if (m == 0) return '$h시간';
    return '$h시간 $m분';
  }
}
