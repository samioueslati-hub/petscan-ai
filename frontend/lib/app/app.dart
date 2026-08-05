import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../features/auth/presentation/splash_screen.dart';
import '../core/theme/app_theme.dart';
import '../features/account/presentation/account_screen.dart';
import '../features/auth/presentation/login_screen.dart';
import '../features/auth/presentation/register_screen.dart';
import '../features/history/presentation/history_screen.dart';
import '../features/screening/presentation/result_screen.dart';
import '../features/screening/presentation/symptom_form_screen.dart';
import '../features/screening/presentation/upload_image_screen.dart';
import '../core/navigation/app_shell.dart';
import '../features/consent/presentation/consent_screen.dart';

import '../features/auth/presentation/forgot_password_screen.dart';
import '../features/auth/presentation/reset_password_screen.dart';

class PetScanApp extends StatelessWidget {
  const PetScanApp({super.key});

  @override
  Widget build(BuildContext context) {
    final router = GoRouter(
      initialLocation: '/',
      routes: [
        GoRoute(path: '/login', builder: (_, __) => const LoginScreen()),
        GoRoute(path: '/register', builder: (_, __) => const RegisterScreen()),
        GoRoute(path: '/screen',builder: (_, __) => const AppShell(currentIndex: 0, child: UploadImageScreen()),),
        GoRoute(path: '/symptoms', builder: (_, __) => const SymptomFormScreen()),
        GoRoute(path: '/result', builder: (_, __) => const ResultScreen()),
        GoRoute(path: '/history',builder: (_, __) => const AppShell(currentIndex: 1, child: HistoryScreen()),),
        GoRoute(path: '/account',builder: (_, __) => const AppShell(currentIndex: 2, child: AccountScreen()),),
        GoRoute(path: '/consent',builder: (_, state) {final isReview = state.uri.queryParameters['review'] == 'true'; return ConsentScreen(isReview: isReview);},),
        GoRoute(path: '/forgot-password',builder: (_, __) => const ForgotPasswordScreen(),),
        GoRoute(path: '/reset-password',builder: (_, state) {final token = state.uri.queryParameters['token'] ?? ''; return ResetPasswordScreen(token: token);},),
        GoRoute(path: '/', builder: (_, __) => const SplashScreen()),
      ],
    );

    return MaterialApp.router(
      title: 'PetScan AI',
      theme: AppTheme.light,
      routerConfig: router,
      debugShowCheckedModeBanner: false,
    );
  }
}
