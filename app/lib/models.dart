/// 입주민 앱에서 쓰는 Spring 응답 클래스 (필드 이름은 docs/API.md 와 같음)

class LoginResult {
  final String token;
  final String name;
  final String unit;

  LoginResult({required this.token, required this.name, required this.unit});

  factory LoginResult.fromJson(Map<String, dynamic> json) => LoginResult(
        token: json['token'] as String,
        name: json['name'] as String,
        unit: json['unit'] as String,
      );
}

class TaskInfo {
  final int id;
  final String type; // ENTRY, EXIT
  final String status; // WAITING, ASSIGNED, IN_PROGRESS, DONE, FAILED
  final String? robotId;
  final String? slotId;
  final String? requestedAt;
  final String? completedAt;
  final int? durationSec;
  final String? failReason;

  TaskInfo({
    required this.id,
    required this.type,
    required this.status,
    this.robotId,
    this.slotId,
    this.requestedAt,
    this.completedAt,
    this.durationSec,
    this.failReason,
  });

  factory TaskInfo.fromJson(Map<String, dynamic> json) => TaskInfo(
        id: json['id'] as int,
        type: json['type'] as String,
        status: json['status'] as String,
        robotId: json['robotId'] as String?,
        slotId: json['slotId'] as String?,
        requestedAt: json['requestedAt'] as String?,
        completedAt: json['completedAt'] as String?,
        durationSec: json['durationSec'] as int?,
        failReason: json['failReason'] as String?,
      );

  String get typeLabel => type == 'EXIT' ? '출차' : '입차';

  bool get isActive => status == 'WAITING' || status == 'ASSIGNED' || status == 'IN_PROGRESS';

  /// 진행 단계 문구
  String get progressLabel {
    switch (status) {
      case 'WAITING':
        return '로봇 배정을 기다리는 중';
      case 'ASSIGNED':
        return '로봇 $robotId 배정됨';
      case 'IN_PROGRESS':
        return '로봇 $robotId 이(가) $typeLabel 중';
      case 'DONE':
        return '$typeLabel 완료 (${timeOf(completedAt)})';
      default:
        return '$typeLabel 실패${failReason != null ? " · $failReason" : ""}';
    }
  }

  /// "2026-12-11T07:30:54" → "07:30:54"
  static String timeOf(String? dateTime) =>
      (dateTime != null && dateTime.length >= 19) ? dateTime.substring(11, 19) : '-';
}

class MyVehicle {
  final int id;
  final String plateNumber;
  final String status; // PARKED, OUT, MOVING
  final String? slotId;
  final TaskInfo? lastTask;

  MyVehicle({required this.id, required this.plateNumber, required this.status, this.slotId, this.lastTask});

  factory MyVehicle.fromJson(Map<String, dynamic> json) => MyVehicle(
        id: json['id'] as int,
        plateNumber: json['plateNumber'] as String,
        status: json['status'] as String,
        slotId: json['slotId'] as String?,
        lastTask: json['lastTask'] == null ? null : TaskInfo.fromJson(json['lastTask'] as Map<String, dynamic>),
      );

  String get statusLabel {
    switch (status) {
      case 'PARKED':
        return '주차 중${slotId != null ? " ($slotId)" : ""}';
      case 'OUT':
        return '외출 중';
      default:
        return '이동 중';
    }
  }
}

class MeInfo {
  final String name;
  final String unit;
  final List<MyVehicle> vehicles;
  final bool operating; // 주차 로봇 운영(시뮬레이션) 중인지

  MeInfo({required this.name, required this.unit, required this.vehicles, required this.operating});

  factory MeInfo.fromJson(Map<String, dynamic> json) => MeInfo(
        name: json['name'] as String,
        unit: json['unit'] as String,
        vehicles: (json['vehicles'] as List).map((e) => MyVehicle.fromJson(e as Map<String, dynamic>)).toList(),
        operating: json['operating'] as bool,
      );
}
