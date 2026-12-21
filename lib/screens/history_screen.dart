import 'package:flutter/material.dart';
import 'package:intl/intl.dart' hide TextDirection;

import '../models/baby_cry_data.dart';
import '../services/app_state.dart';
import '../services/cry_stats.dart';
import '../services/cry_translator.dart';
import '../theme.dart';

/// 울음 기록 화면: 오늘 통계 요약 + 시간순 이벤트 목록.
/// 아기별 울음 패턴을 파악하는 데 활용한다.
class HistoryScreen extends StatelessWidget {
  final AppState appState;
  const HistoryScreen({super.key, required this.appState});

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: appState,
      builder: (context, _) {
        final history = appState.history;
        return Scaffold(
          appBar: AppBar(
            title: const Text('울음 기록'),
            actions: [
              if (history.isNotEmpty)
                IconButton(
                  tooltip: '기록 전체 삭제',
                  icon: const Icon(Icons.delete_outline),
                  onPressed: () => _confirmClear(context),
                ),
            ],
          ),
          body: history.isEmpty
              ? const _EmptyView()
              : ListView(
                  padding: const EdgeInsets.all(20),
                  children: [
                    _TodaySummary(history: history),
                    const SizedBox(height: 16),
                    _PatternChart(history: history, now: appState.clock()),
                    const SizedBox(height: 20),
                    const Text(
                      '최근 이벤트',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                        color: AppColors.textDark,
                      ),
                    ),
                    const SizedBox(height: 10),
                    ...history.map((e) => _HistoryTile(data: e, appState: appState)),
                  ],
                ),
        );
      },
    );
  }

  Future<void> _confirmClear(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('기록 삭제'),
        content: const Text('저장된 울음 기록을 모두 삭제할까요?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('취소'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('삭제', style: TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );
    if (confirmed == true) await appState.clearHistory();
  }
}

class _EmptyView extends StatelessWidget {
  const _EmptyView();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text('🍼', style: TextStyle(fontSize: 56)),
          SizedBox(height: 14),
          Text(
            '아직 기록된 울음이 없어요',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: AppColors.textDark,
            ),
          ),
          SizedBox(height: 6),
          Text(
            '기기가 울음을 감지하면 자동으로 기록됩니다.',
            style: TextStyle(fontSize: 13, color: AppColors.textGrey),
          ),
        ],
      ),
    );
  }
}

/// 오늘 감지된 울음의 카테고리별 횟수 요약.
class _TodaySummary extends StatelessWidget {
  final List<BabyCryData> history;
  const _TodaySummary({required this.history});

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final today = history.where((e) =>
        e.timestamp.year == now.year &&
        e.timestamp.month == now.month &&
        e.timestamp.day == now.day);

    final counts = <String, int>{};
    for (final e in today) {
      final key = CryTranslator.translate(e.detectedSound).sound;
      counts[key] = (counts[key] ?? 0) + 1;
    }
    final total = today.length;

    return Container(
      padding: const EdgeInsets.all(18),
      decoration: cardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.insights, color: AppColors.primary, size: 18),
              const SizedBox(width: 6),
              const Text(
                '오늘의 울음 요약',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                  color: AppColors.textDark,
                ),
              ),
              const Spacer(),
              Text(
                '총 $total회',
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppColors.primary,
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          if (total == 0)
            const Text(
              '오늘은 아직 감지된 울음이 없어요.',
              style: TextStyle(fontSize: 13, color: AppColors.textGrey),
            )
          else
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: CryTranslator.all
                  .where((r) => r.isCry && (counts[r.sound] ?? 0) > 0)
                  .map((r) => Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 12, vertical: 7),
                        decoration: BoxDecoration(
                          color: r.color.withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Text(
                          '${r.emoji} ${r.categoryKo} ${counts[r.sound]}회',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.bold,
                            color: r.color,
                          ),
                        ),
                      ))
                  .toList(),
            ),
        ],
      ),
    );
  }
}

class _HistoryTile extends StatelessWidget {
  final BabyCryData data;
  final AppState appState;
  const _HistoryTile({required this.data, required this.appState});

  Future<void> _pickCause(BuildContext context) async {
    final picked = await showModalBottomSheet<String>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(20, 18, 20, 6),
              child: Text('달래 보니 실제 원인은?',
                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold)),
            ),
            for (final r in CryTranslator.all.where((r) => r.isCry))
              ListTile(
                leading: Text(r.emoji, style: const TextStyle(fontSize: 22)),
                title: Text(r.categoryKo),
                trailing: data.confirmedSound == r.sound
                    ? const Icon(Icons.check, color: AppColors.primary)
                    : null,
                onTap: () => Navigator.pop(context, r.sound),
              ),
            if (data.confirmedSound != null)
              ListTile(
                leading: const Icon(Icons.close),
                title: const Text('표시 지우기'),
                onTap: () => Navigator.pop(context, ''),
              ),
          ],
        ),
      ),
    );
    if (picked == null) return;
    await appState.confirmCause(data, picked.isEmpty ? null : picked);
  }

  @override
  Widget build(BuildContext context) {
    final result = CryTranslator.translate(data.detectedSound);
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: cardDecoration(),
      child: Row(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: result.color.withValues(alpha: 0.1),
              shape: BoxShape.circle,
            ),
            child: Center(
              child: Text(result.emoji, style: const TextStyle(fontSize: 22)),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  result.categoryKo,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                    color: AppColors.textDark,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  DateFormat('M월 d일 (E) a h:mm', 'ko_KR')
                      .format(data.timestamp),
                  style: const TextStyle(
                      fontSize: 12, color: AppColors.textGrey),
                ),
                const SizedBox(height: 4),
                InkWell(
                  onTap: () => _pickCause(context),
                  child: Text(
                    data.confirmedSound == null
                        ? '실제 원인 표시하기 ›'
                        : '실제 원인: ${CryTranslator.translate(data.confirmedSound!).categoryKo} ✓',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: data.confirmedSound == null
                          ? AppColors.primary
                          : AppColors.live,
                    ),
                  ),
                ),
              ],
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                '${(data.confidenceScore * 100).toInt()}%',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w800,
                  color: result.color,
                ),
              ),
              Text(
                '${data.decibelLevel} dB',
                style: const TextStyle(
                    fontSize: 11, color: AppColors.textGrey),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// 울음 패턴 그래프: 최근 24시간(시간대별)과 최근 7일(날짜별) 횟수.
/// 외부 차트 패키지 없이 CustomPainter로 그린다.
class _PatternChart extends StatefulWidget {
  final List<BabyCryData> history;
  final DateTime now;
  const _PatternChart({required this.history, required this.now});

  @override
  State<_PatternChart> createState() => _PatternChartState();
}

class _PatternChartState extends State<_PatternChart> {
  bool _week = false;

  @override
  Widget build(BuildContext context) {
    final counts = _week
        ? CryStats.byDay(widget.history, widget.now)
        : CryStats.byHour(widget.history, widget.now);
    final labels = _week
        ? [
            for (var i = 6; i >= 0; i--)
              DateFormat('E', 'ko_KR')
                  .format(widget.now.subtract(Duration(days: i)))
          ]
        : const ['0시', '', '', '6시', '', '', '12시', '', '', '18시', '', ''];
    final total = counts.fold<int>(0, (a, b) => a + b);
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: cardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.bar_chart, color: AppColors.primary, size: 18),
              const SizedBox(width: 6),
              const Text('울음 패턴',
                  style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textDark)),
              const Spacer(),
              SegmentedButton<bool>(
                showSelectedIcon: false,
                style: const ButtonStyle(
                  visualDensity: VisualDensity.compact,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                segments: const [
                  ButtonSegment(value: false, label: Text('24시간')),
                  ButtonSegment(value: true, label: Text('7일')),
                ],
                selected: {_week},
                onSelectionChanged: (v) => setState(() => _week = v.first),
              ),
            ],
          ),
          const SizedBox(height: 14),
          SizedBox(
            height: 120,
            child: CustomPaint(
              size: Size.infinite,
              painter: _BarPainter(
                counts,
                barsPerLabel: _week ? 1 : 2,
                labels: labels,
              ),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            total == 0
                ? (_week ? '최근 7일 동안 기록이 없어요.' : '최근 24시간 동안 기록이 없어요.')
                : _week
                    ? '최근 7일 동안 $total회'
                    : '울음이 가장 많았던 시간: ${CryStats.peakHour(counts)}시대',
            style: const TextStyle(fontSize: 12, color: AppColors.textGrey),
          ),
        ],
      ),
    );
  }
}

class _BarPainter extends CustomPainter {
  final List<int> counts;
  final List<String> labels;
  final int barsPerLabel; // 24시간 그래프는 라벨 1개가 막대 2개
  _BarPainter(this.counts, {required this.labels, required this.barsPerLabel});

  @override
  void paint(Canvas canvas, Size size) {
    const labelH = 16.0;
    final chartH = size.height - labelH;
    final maxV = counts.fold<int>(1, (a, b) => b > a ? b : a);
    final slot = size.width / counts.length;
    final barW = slot * 0.62;
    final base = Paint()..color = AppColors.border;
    final bar = Paint()..color = AppColors.primary;
    canvas.drawLine(Offset(0, chartH), Offset(size.width, chartH), base);
    for (var i = 0; i < counts.length; i++) {
      final h = counts[i] == 0 ? 0.0 : (chartH - 4) * counts[i] / maxV;
      final x = i * slot + (slot - barW) / 2;
      canvas.drawRRect(
        RRect.fromRectAndCorners(
          Rect.fromLTWH(x, chartH - h, barW, h),
          topLeft: const Radius.circular(3),
          topRight: const Radius.circular(3),
        ),
        bar,
      );
    }
    for (var j = 0; j < labels.length; j++) {
      if (labels[j].isEmpty) continue;
      final tp = TextPainter(
        text: TextSpan(
            text: labels[j],
            style: const TextStyle(fontSize: 10, color: AppColors.textGrey)),
        textDirection: TextDirection.ltr,
      )..layout();
      final x = j * barsPerLabel * slot +
          (barsPerLabel == 1 ? (slot - tp.width) / 2 : 0);
      tp.paint(canvas, Offset(x.clamp(0, size.width - tp.width), chartH + 3));
    }
  }

  @override
  bool shouldRepaint(_BarPainter old) =>
      old.counts.toString() != counts.toString() || old.labels != labels;
}
