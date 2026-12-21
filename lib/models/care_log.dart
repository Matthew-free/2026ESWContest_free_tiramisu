/// 부모가 앱에서 한 번 눌러 남기는 돌봄 기록 (수유, 기저귀, 재우기, 트림).
///
/// 울음 소리만으로 원인을 맞히기는 어렵기 때문에(공개 데이터 5종 분류 16%),
/// "마지막으로 언제 먹였는지" 같은 상황 정보를 함께 써서 원인을 추천한다.
enum CareType { feed, diaper, sleep, burp }

extension CareTypeInfo on CareType {
  String get labelKo => switch (this) {
        CareType.feed => '수유',
        CareType.diaper => '기저귀',
        CareType.sleep => '재우기',
        CareType.burp => '트림',
      };

  String get emoji => switch (this) {
        CareType.feed => '🍼',
        CareType.diaper => '👶',
        CareType.sleep => '😴',
        CareType.burp => '😮‍💨',
      };

  /// 이 돌봄으로 해결되는 울음 태그 (CryTranslator 키와 같다).
  String get relatedSound => switch (this) {
        CareType.feed => 'Neh',
        CareType.diaper => 'Heh',
        CareType.sleep => 'Owh',
        CareType.burp => 'Eh',
      };
}

class CareEvent {
  final CareType type;
  final DateTime time;

  const CareEvent(this.type, this.time);

  factory CareEvent.fromJson(Map<String, dynamic> json) => CareEvent(
        CareType.values.byName(json['type'] as String),
        DateTime.parse(json['time'] as String).toLocal(),
      );

  Map<String, dynamic> toJson() => {
        'type': type.name,
        'time': time.toIso8601String(),
      };
}
