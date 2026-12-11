import 'package:flutter_test/flutter_test.dart';

import 'package:app/models.dart';

// 화면은 서버를 계속 조회하므로, 응답 해석(JSON → 객체)과 표시 문구를 테스트한다
void main() {
  test('내 정보 응답을 읽고 차량 상태·진행 문구를 만든다', () {
    final me = MeInfo.fromJson({
      'name': '김민준',
      'unit': '101동 101호',
      'operating': true,
      'vehicles': [
        {
          'id': 1,
          'plateNumber': '12가3456',
          'status': 'PARKED',
          'slotId': 'P1',
          'lastTask': {'id': 5, 'type': 'EXIT', 'status': 'ASSIGNED', 'robotId': 'R2'},
        },
      ],
    });

    final car = me.vehicles.first;
    expect(car.statusLabel, '주차 중 (P1)');
    expect(car.lastTask!.isActive, true);
    expect(car.lastTask!.progressLabel, '로봇 R2 배정됨');
  });

  test('완료된 요청은 완료 시각만 잘라 보여준다', () {
    final task = TaskInfo.fromJson({
      'id': 2,
      'type': 'ENTRY',
      'status': 'DONE',
      'completedAt': '2026-12-11T18:23:27',
    });
    expect(task.progressLabel, '입차 완료 (18:23:27)');
  });
}
