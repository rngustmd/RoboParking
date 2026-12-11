import 'dart:convert';

import 'package:http/http.dart' as http;

import 'api_config.dart';
import 'models.dart';

/// 서버가 보낸 에러 { "error", "message" } 를 화면에 보여주기 위한 예외
class ApiError implements Exception {
  final String code;
  final String message;
  ApiError(this.code, this.message);

  @override
  String toString() => message;
}

/// 입주민 API 호출 모음. 로그인하면 토큰을 기억해 두고 이후 요청에 붙인다.
class Api {
  static String? _token;

  static bool get loggedIn => _token != null;

  static void logout() => _token = null;

  static Map<String, String> _headers() => {
        'Content-Type': 'application/json',
        if (_token != null) 'Authorization': 'Bearer $_token',
      };

  static Uri _uri(String path) => Uri.parse('${ApiConfig.baseUrl}$path');

  /// 응답 본문을 한글이 깨지지 않게 풀고, 에러면 ApiError 로 던진다
  static dynamic _decode(http.Response res) {
    final body = res.bodyBytes.isEmpty ? null : jsonDecode(utf8.decode(res.bodyBytes));
    if (res.statusCode >= 400) {
      if (body is Map<String, dynamic> && body['message'] != null) {
        throw ApiError(body['error'] as String? ?? 'ERROR', body['message'] as String);
      }
      throw ApiError('HTTP_${res.statusCode}', '요청에 실패했어요 (${res.statusCode})');
    }
    return body;
  }

  static Future<LoginResult> login(String loginId, String password) async {
    final res = await http
        .post(_uri('/api/residents/login'),
            headers: _headers(), body: jsonEncode({'loginId': loginId, 'password': password}))
        .timeout(const Duration(seconds: 5));
    final result = LoginResult.fromJson(_decode(res) as Map<String, dynamic>);
    _token = result.token;
    return result;
  }

  static Future<MeInfo> fetchMe() async {
    final res = await http.get(_uri('/api/residents/me'), headers: _headers()).timeout(const Duration(seconds: 5));
    return MeInfo.fromJson(_decode(res) as Map<String, dynamic>);
  }

  /// type: "EXIT"(출차) 또는 "ENTRY"(입차)
  static Future<TaskInfo> requestTask(int vehicleId, String type) async {
    final res = await http
        .post(_uri('/api/residents/me/tasks'), headers: _headers(), body: jsonEncode({'vehicleId': vehicleId, 'type': type}))
        .timeout(const Duration(seconds: 5));
    return TaskInfo.fromJson(_decode(res) as Map<String, dynamic>);
  }
}
