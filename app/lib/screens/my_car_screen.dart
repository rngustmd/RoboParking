import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../models.dart';
import 'login_screen.dart';

/// 내 차: 상태(주차 중/외출 중), 출차·입차 요청 버튼, 최근 요청 진행 상황.
/// 2초마다 서버에서 다시 읽어 진행 상황을 갱신한다.
class MyCarScreen extends StatefulWidget {
  final String name;
  final String unit;

  const MyCarScreen({super.key, required this.name, required this.unit});

  @override
  State<MyCarScreen> createState() => _MyCarScreenState();
}

class _MyCarScreenState extends State<MyCarScreen> {
  Timer? _timer;
  bool _loading = false;
  bool _sending = false;
  MeInfo? _me;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 2), (_) => _load());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    if (_loading) return;
    _loading = true;
    try {
      final me = await Api.fetchMe();
      if (!mounted) return;
      setState(() {
        _me = me;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      if (e is ApiError && e.code == 'LOGIN_REQUIRED') {
        _logout();
        return;
      }
      setState(() => _error = e is ApiError ? e.message : '서버에 연결할 수 없어요');
    } finally {
      _loading = false;
    }
  }

  Future<void> _request(MyVehicle vehicle, String type) async {
    setState(() => _sending = true);
    try {
      await Api.requestTask(vehicle.id, type);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('${type == "EXIT" ? "출차" : "입차"} 요청을 보냈어요. 로봇을 배정하는 중이에요.')),
      );
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e is ApiError ? e.message : '요청을 보내지 못했어요')),
      );
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  void _logout() {
    Api.logout();
    Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const LoginScreen()));
  }

  @override
  Widget build(BuildContext context) {
    final me = _me;
    return Scaffold(
      appBar: AppBar(
        title: Text('${widget.unit} ${widget.name}님'),
        actions: [IconButton(onPressed: _logout, icon: const Icon(Icons.logout), tooltip: '로그아웃')],
      ),
      body: me == null
          ? Center(child: _error != null ? Text(_error!) : const CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (!me.operating)
                    const Card(
                      color: Color(0xFFFFF3E0),
                      child: ListTile(
                        leading: Icon(Icons.info_outline),
                        title: Text('지금은 주차 로봇이 운영 중이 아니에요'),
                        subtitle: Text('관리자가 운영을 시작하면 요청할 수 있어요'),
                      ),
                    ),
                  if (_error != null) Text(_error!, style: const TextStyle(color: Colors.red)),
                  ...me.vehicles.map((v) => _vehicleCard(v, me.operating)),
                ],
              ),
            ),
    );
  }

  Widget _vehicleCard(MyVehicle v, bool operating) {
    final task = v.lastTask;
    final busy = task != null && task.isActive;
    final canExit = operating && !busy && !_sending && v.status == 'PARKED';
    final canEntry = operating && !busy && !_sending && v.status == 'OUT';

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.directions_car, size: 32, color: Colors.indigo),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(v.plateNumber, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                      Text(v.statusLabel, style: const TextStyle(color: Colors.black54)),
                    ],
                  ),
                ),
              ],
            ),
            if (task != null) ...[
              const SizedBox(height: 12),
              Row(
                children: [
                  if (busy)
                    const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  else
                    Icon(task.status == 'DONE' ? Icons.check_circle : Icons.error,
                        size: 18, color: task.status == 'DONE' ? Colors.green : Colors.red),
                  const SizedBox(width: 8),
                  Expanded(child: Text('최근 요청: ${task.progressLabel}')),
                ],
              ),
            ],
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: canExit ? () => _request(v, 'EXIT') : null,
                    icon: const Icon(Icons.logout),
                    label: const Text('출차 요청'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: canEntry ? () => _request(v, 'ENTRY') : null,
                    icon: const Icon(Icons.login),
                    label: const Text('입차 요청'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
