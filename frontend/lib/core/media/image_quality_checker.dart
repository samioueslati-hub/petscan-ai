import 'dart:typed_data';
import 'package:image/image.dart' as img;

class ImageQualityResult {
  const ImageQualityResult(this.passed, this.issues);

  final bool passed;
  final List<String> issues;
}

/// Runs on a background isolate via `compute()` — must be a top-level function.
ImageQualityResult analyzeImageQuality(Uint8List bytes) {
  final decoded = img.decodeImage(bytes);
  if (decoded == null) {
    return const ImageQualityResult(
        false, ['Could not read this photo. Try a different one.']);
  }

  final issues = <String>[];

  const minWidth = 400;
  const minHeight = 400;
  if (decoded.width < minWidth || decoded.height < minHeight) {
    issues.add('Photo resolution is too low. Use a clearer, higher-res photo.');
  }

  // Downscale for fast analysis — quality checks don't need full resolution.
  final small = img.copyResize(decoded, width: 300);
  final gray = img.grayscale(small);

  const minBrightness = 40; // 0-255 scale
  final brightness = _averageBrightness(gray);
  if (brightness < minBrightness) {
    issues.add('Photo looks too dark. Try better lighting.');
  }

  const minSharpness = 60; // tuned empirically, adjust if too strict/loose
  final sharpness = _laplacianVariance(gray);
  if (sharpness < minSharpness) {
    issues.add('Photo looks blurry. Hold steady and try again.');
  }

  return ImageQualityResult(issues.isEmpty, issues);
}

double _averageBrightness(img.Image gray) {
  double total = 0;
  var count = 0;
  for (final pixel in gray) {
    total += pixel.luminance;
    count++;
  }
  return count == 0 ? 0 : total / count;
}

double _laplacianVariance(img.Image gray) {
  const kernel = [0, 1, 0, 1, -4, 1, 0, 1, 0];
  final w = gray.width;
  final h = gray.height;
  final values = <double>[];

  for (var y = 1; y < h - 1; y++) {
    for (var x = 1; x < w - 1; x++) {
      double sum = 0;
      var k = 0;
      for (var ky = -1; ky <= 1; ky++) {
        for (var kx = -1; kx <= 1; kx++) {
          sum += kernel[k] * gray.getPixel(x + kx, y + ky).luminance;
          k++;
        }
      }
      values.add(sum);
    }
  }

  if (values.isEmpty) return 0;
  final mean = values.reduce((a, b) => a + b) / values.length;
  final variance = values
          .map((v) => (v - mean) * (v - mean))
          .reduce((a, b) => a + b) /
      values.length;
  return variance;
}