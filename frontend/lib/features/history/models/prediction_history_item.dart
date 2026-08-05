class PredictionHistoryItem {
  const PredictionHistoryItem({
    required this.id,
    required this.selectedSpecies,
    required this.selectedBodyArea,
    required this.urgency,
    required this.status,
    required this.createdAt,
    this.predictedLabel,
    this.confidence,
    this.petId,
    this.petName,
  });

  final String id;
  final String selectedSpecies;
  final String selectedBodyArea;
  final String? predictedLabel;
  final double? confidence;
  final String urgency;
  final String status;
  final DateTime createdAt;
  final String? petId;
  final String? petName;

  factory PredictionHistoryItem.fromJson(Map<String, dynamic> json) {
    return PredictionHistoryItem(
      id: json['id'] as String,
      selectedSpecies: json['selected_species'] as String,
      selectedBodyArea: json['selected_body_area'] as String,
      predictedLabel: json['predicted_label'] as String?,
      confidence: (json['confidence'] as num?)?.toDouble(),
      urgency: json['urgency'] as String,
      status: json['status'] as String,
      createdAt: DateTime.parse(json['created_at'] as String).toLocal(),
      petId: json['pet_id'] as String?,
      petName: json['pet_name'] as String?,
    );
  }

  String get title {
    if (status == 'refused') {
      return 'Screening result unavailable';
    }
    if (predictedLabel == null || predictedLabel!.startsWith('healthy')) {
      return 'No obvious ${selectedBodyArea.toLowerCase()} concern detected';
    }
    return _messageForLabel(predictedLabel!);
  }

  String get subtitle {
    final confidenceText = confidence == null
        ? 'confidence unavailable'
        : '${(confidence! * 100).round()}% confidence';
    return '${_titleCase(selectedSpecies)} - ${_titleCase(selectedBodyArea)} - ${_titleCase(urgency)} urgency - $confidenceText';
  }

  String get formattedDate {
    final month = createdAt.month.toString().padLeft(2, '0');
    final day = createdAt.day.toString().padLeft(2, '0');
    final hour = createdAt.hour.toString().padLeft(2, '0');
    final minute = createdAt.minute.toString().padLeft(2, '0');
    return '${createdAt.year}-$month-$day $hour:$minute';
  }

  static String _messageForLabel(String label) {
    return switch (label) {
      'dermatitis_suspected' => 'Possible skin inflammation detected',
      'ringworm_suspected' =>
        'Possible circular or scaly skin irritation detected',
      'hotspot' => 'Possible moist or irritated skin area detected',
      'hair_loss' => 'Possible hair loss pattern detected',
      'red_eye' => 'Possible eye redness detected',
      'eye_discharge' => 'Possible eye discharge detected',
      'cloudy_eye' => 'Possible cloudy eye appearance detected',
      'swollen_eye' => 'Possible eye swelling detected',
      _ => 'Possible ${label.replaceAll('_', ' ')} detected',
    };
  }

  static String _titleCase(String value) {
    if (value.isEmpty) {
      return value;
    }
    return value[0].toUpperCase() + value.substring(1).toLowerCase();
  }
}