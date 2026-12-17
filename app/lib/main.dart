import 'package:material_ui/material_ui.dart';

import 'screens/login_screen.dart';

/// RoboParking 입주민 앱: 로그인 → 내 차 → 출차·입차 요청
/// (관제 화면은 web 폴더의 React 관제 웹)
void main() {
  runApp(const RoboParkingApp());
}

class RoboParkingApp extends StatelessWidget {
  const RoboParkingApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RoboParking',
      debugShowCheckedModeBanner: false, // 오른쪽 위 DEBUG 띠 숨김
      theme: ThemeData(colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo)),
      home: const LoginScreen(),
    );
  }
}
