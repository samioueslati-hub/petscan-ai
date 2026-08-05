class PredictionResult {
  PredictionResult({
    required this.status,
    required this.urgency,
    required this.screeningMessage,
    required this.recommendation,
    this.predictedLabel,
    this.confidence,
    this.refusalReason,
  });

  final String status;
  final String urgency;
  final String screeningMessage;
  final String recommendation;
  final String? predictedLabel;
  final double? confidence;
  final String? refusalReason;

  factory PredictionResult.fromJson(Map<String, dynamic> json) =>
      PredictionResult(
        status: json['status'] as String,
        urgency: json['urgency'] as String,
        screeningMessage: json['screening_message'] as String,
        recommendation: json['recommendation'] as String,
        predictedLabel: json['predicted_label'] as String?,
        confidence: (json['confidence'] as num?)?.toDouble(),
        refusalReason: json['refusal_reason'] as String?,
      );
}
