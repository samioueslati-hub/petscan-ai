import 'package:flutter/material.dart';

class AuthColors {
  static const darkGreen = Color(0xFF2F5D50);
  static const sageGreen = Color(0xFFAED4C0);
  static const pillFill = Color(0xFF7FB69E);
}

InputDecoration authPillDecoration(String hint) {
  return InputDecoration(
    hintText: hint,
    hintStyle: TextStyle(color: AuthColors.darkGreen.withValues(alpha: 0.7)),
    filled: true,
    fillColor: AuthColors.pillFill,
    contentPadding: const EdgeInsets.symmetric(vertical: 18, horizontal: 24),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(30),
      borderSide: BorderSide.none,
    ),
  );
}

class TornPaperClipper extends CustomClipper<Path> {
  @override
  Path getClip(Size size) {
    final path = Path();
    final random = _SeededRandom(42);
    const segmentWidth = 18.0;
    final segments = (size.width / segmentWidth).ceil();

    path.moveTo(0, 24);
    for (int i = 0; i <= segments; i++) {
      final x = i * segmentWidth;
      final y = 12 + random.nextDouble() * 24;
      path.lineTo(x, y);
    }
    path.lineTo(size.width, size.height);
    path.lineTo(0, size.height);
    path.close();
    return path;
  }

  @override
  bool shouldReclip(covariant CustomClipper<Path> oldClipper) => false;
}

class _SeededRandom {
  _SeededRandom(int seed) : _state = seed;
  int _state;

  double nextDouble() {
    _state = (_state * 1103515245 + 12345) & 0x7fffffff;
    return (_state % 1000) / 1000.0;
  }
}

/// Shared white-top / torn-paper-sage-bottom shell used across auth-style screens.
class AuthShell extends StatelessWidget {
  const AuthShell({
    super.key,
    required this.child,
    this.showLogo = true,
    this.leading,
  });

  final Widget child;
  final bool showLogo;
  final Widget? leading;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: Stack(
        children: [
          Column(
            children: [
              if (showLogo)
                Padding(
                  padding: const EdgeInsets.only(top: 24, bottom: 8),
                  child: Column(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(18),
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          border: Border.all(
                              color: AuthColors.darkGreen.withValues(alpha: 0.4)),
                        ),
                        child: Icon(Icons.pets,
                            size: 48, color: AuthColors.darkGreen),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        'IneedU',
                        style: TextStyle(
                          fontSize: 26,
                          fontWeight: FontWeight.w800,
                          color: AuthColors.darkGreen,
                        ),
                      ),
                    ],
                  ),
                )
              else
                const SizedBox(height: 60),
              Expanded(
                child: ClipPath(
                  clipper: TornPaperClipper(),
                  child: Container(
                    width: double.infinity,
                    color: AuthColors.sageGreen,
                    child: SafeArea(
                      top: false,
                      child: SingleChildScrollView(
                        padding: const EdgeInsets.fromLTRB(28, 48, 28, 24),
                        child: child,
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
          if (leading != null)
            SafeArea(
              child: Padding(
                padding: const EdgeInsets.only(left: 8, top: 8),
                child: leading,
              ),
            ),
        ],
      ),
    );
  }
}