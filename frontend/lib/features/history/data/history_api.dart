import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../models/prediction_history_item.dart';

final historyApiProvider =
    Provider<HistoryApi>((ref) => HistoryApi(ref.watch(dioProvider)));

final predictionHistoryProvider =
    FutureProvider.autoDispose<List<PredictionHistoryItem>>((ref) async {
  return ref.watch(historyApiProvider).listHistory();
});

class HistoryApi {
  HistoryApi(this._dio);

  final Dio _dio;

  Future<List<PredictionHistoryItem>> listHistory() async {
    final response = await _dio.get('/predictions/history');
    final data = response.data;
    if (data is! List) {
      throw const FormatException('Invalid history response');
    }
    return data
        .whereType<Map<String, dynamic>>()
        .map(PredictionHistoryItem.fromJson)
        .toList(growable: false);
  }

  Future<void> clearHistory({required bool keepForTraining}) async {
    await _dio.delete(
      '/predictions/history',
      data: {'keep_for_training': keepForTraining},
    );
  }
}