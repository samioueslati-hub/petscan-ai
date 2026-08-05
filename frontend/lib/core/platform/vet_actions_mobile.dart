import 'package:url_launcher/url_launcher.dart';

import 'vet_actions_platform.dart';

VetActionsPlatform createVetActions() => _MobileVetActions();

class _MobileVetActions implements VetActionsPlatform {
  @override
  Future<bool> openNearbyVetSearch() {
    final uri = Uri.parse(
        'https://www.google.com/maps/search/?api=1&query=veterinarian+near+me');
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  @override
  Future<bool> callEmergencyVet(String phoneNumber) {
    final uri = Uri(scheme: 'tel', path: phoneNumber);
    return launchUrl(uri);
  }
}