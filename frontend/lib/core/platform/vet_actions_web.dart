import 'package:flutter/services.dart' show Clipboard, ClipboardData;
import 'package:url_launcher/url_launcher.dart';

import 'vet_actions_platform.dart';

VetActionsPlatform createVetActions() => _WebVetActions();

class _WebVetActions implements VetActionsPlatform {
  @override
  Future<bool> openNearbyVetSearch() {
    final uri = Uri.parse(
        'https://www.google.com/maps/search/?api=1&query=veterinarian+near+me');
    // url_launcher's web backend opens external URLs in a new tab for
    // LaunchMode.externalApplication — same call as mobile, no split needed.
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  @override
  Future<bool> callEmergencyVet(String phoneNumber) async {
    // Desktop browsers generally have no reliable way to handle tel: links,
    // and url_launcher's canLaunchUrl doesn't reliably detect that ahead of
    // time on web — attempting the launch tends to silently do nothing
    // rather than fail cleanly. Copying the number is the dependable action
    // here; the caller (result_screen.dart) should show a confirmation like
    // "Number copied to clipboard" when this returns true.
    await Clipboard.setData(ClipboardData(text: phoneNumber));
    return true;
  }
}