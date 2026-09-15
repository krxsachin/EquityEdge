import { CommonModule } from '@angular/common';
import { Component, OnDestroy, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Subscription, interval } from 'rxjs';

import { AuthService } from '../../auth/auth-module';
import { UserRole } from '../../auth/auth';
import { AuthApi } from '../../core/api';

export interface StoreItem {
  id?: string;
  store_id: string;
  name: string;
  location?: string;
  address?: string;
  status?: string;
  phone?: string;
  email?: string;
}

@Component({
  selector: 'app-register',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrls: ['./register.css'],
})
export class RegisterComponent implements OnInit, OnDestroy {
  // Step navigation: 'form' | 'otp' | 'completed_pending' | 'completed_customer'
  currentStep: 'form' | 'otp' | 'completed_pending' | 'completed_customer' = 'form';

  // Form Fields
  name = '';
  email = '';
  phone = '';
  password = '';
  confirmPassword = '';
  role: UserRole = 'customer';

  // Store Selection
  stores: StoreItem[] = [];
  filteredStores: StoreItem[] = [];
  storeSearchTerm = '';
  selectedStoreId = '';
  selectedStoreName = '';
  selectedStoreLocation = '';
  showStoreDropdown = false;
  isLoadingStores = false;

  // Form UI states
  showPassword = false;
  showConfirmPassword = false;
  isLoading = false;
  errorMessage = '';
  successMessage = '';

  // Registered Context for OTP
  registeredUserId = '';
  registeredUserEmail = '';
  registeredUserPhone = '';
  registeredUserRole = '';

  // Dual OTP State
  emailOtpCode = '';
  phoneOtpCode = '';
  isEmailVerified = false;
  isPhoneVerified = false;
  isVerifyingEmail = false;
  isVerifyingPhone = false;
  emailOtpError = '';
  phoneOtpError = '';
  emailOtpSuccess = '';
  phoneOtpSuccess = '';

  // Timers & Cooldowns
  emailExpiresSeconds = 300; // 5 minutes
  phoneExpiresSeconds = 300; // 5 minutes
  emailResendCooldown = 30; // 30 seconds
  phoneResendCooldown = 30; // 30 seconds
  debugEmailOtp = '';
  debugPhoneOtp = '';

  private timerSubscription?: Subscription;

  // Only allowed public roles: Super Admin and Super User are strictly prohibited
  readonly allowedRoles: { value: UserRole; label: string; desc: string }[] = [
    {
      value: 'customer',
      label: 'Retail Customer',
      desc: 'Institutional AI signals, algorithmic trading, live option chains & portfolio tracking',
    },
    {
      value: 'agent',
      label: 'Operational Agent',
      desc: 'Inventory catalog updates, product listing management & bill generation',
    },
  ];

  constructor(
    private readonly auth: AuthService,
    private readonly authApi: AuthApi,
    private readonly router: Router,
  ) {}

  ngOnInit(): void {
    this.loadStores();
  }

  ngOnDestroy(): void {
    this.stopTimer();
  }

  loadStores(): void {
    this.isLoadingStores = true;
    this.authApi.getPublicStores().subscribe({
      next: (stores) => {
        this.isLoadingStores = false;
        this.stores = stores || [];
        this.filteredStores = [...this.stores];
        if (this.stores.length > 0 && !this.selectedStoreId) {
          // Pre-select the primary hub if available
          const bkc = this.stores.find((s) => s.store_id === 'STR-011') || this.stores[0];
          this.selectStore(bkc);
        }
      },
      error: () => {
        this.isLoadingStores = false;
        // Fallback default stores if offline
        this.stores = [
          { store_id: 'STR-011', name: 'BKC Wealth Hub, Mumbai', location: 'Mumbai' },
          { store_id: 'STR-001', name: 'Downtown Branch', location: 'Mumbai' },
          { store_id: 'STR-004', name: 'BKC Financial Center', location: 'Mumbai' },
          { store_id: 'STR-005', name: 'Connaught Place Branch', location: 'Delhi' },
        ];
        this.filteredStores = [...this.stores];
        this.selectStore(this.stores[0]);
      },
    });
  }

  filterStores(): void {
    const term = this.storeSearchTerm.toLowerCase().trim();
    if (!term) {
      this.filteredStores = [...this.stores];
      return;
    }
    this.filteredStores = this.stores.filter(
      (s) =>
        s.name.toLowerCase().includes(term) ||
        s.store_id.toLowerCase().includes(term) ||
        (s.location && s.location.toLowerCase().includes(term))
    );
  }

  selectStore(store: StoreItem): void {
    this.selectedStoreId = store.store_id;
    this.selectedStoreName = store.name;
    this.selectedStoreLocation = store.location || store.address || '';
    this.showStoreDropdown = false;
    this.errorMessage = '';
  }

  toggleStoreDropdown(): void {
    this.showStoreDropdown = !this.showStoreDropdown;
    if (this.showStoreDropdown) {
      this.filteredStores = [...this.stores];
      this.storeSearchTerm = '';
    }
  }

  get hasMinLength(): boolean {
    return this.password.length >= 8;
  }

  get hasUppercase(): boolean {
    return /[A-Z]/.test(this.password);
  }

  get hasLowercase(): boolean {
    return /[a-z]/.test(this.password);
  }

  get hasDigit(): boolean {
    return /[0-9]/.test(this.password);
  }

  get hasSpecialChar(): boolean {
    return /[^a-zA-Z0-9\s]/.test(this.password);
  }

  get strengthScore(): number {
    let score = 0;
    if (this.hasMinLength) score++;
    if (this.hasUppercase) score++;
    if (this.hasLowercase) score++;
    if (this.hasDigit) score++;
    if (this.hasSpecialChar) score++;
    return score;
  }

  get strengthLabel(): string {
    if (!this.password) return '';
    if (this.strengthScore <= 2) return 'Weak';
    if (this.strengthScore <= 4) return 'Moderate';
    return 'Strong';
  }

  get strengthColorClass(): string {
    if (this.strengthScore <= 2) return 'bg-rose-500';
    if (this.strengthScore <= 4) return 'bg-amber-500';
    return 'bg-emerald-400';
  }

  get passwordsMatch(): boolean {
    return Boolean(this.password && this.confirmPassword && this.password === this.confirmPassword);
  }

  get isFormValid(): boolean {
    return (
      Boolean(this.name.trim()) &&
      Boolean(this.email.trim()) &&
      Boolean(this.phone.trim()) &&
      Boolean(this.selectedStoreId.trim()) &&
      this.strengthScore >= 5 &&
      this.passwordsMatch &&
      (this.role === 'customer' || this.role === 'agent')
    );
  }

  formatTime(totalSeconds: number): string {
    if (totalSeconds <= 0) return '00:00';
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  }

  startTimer(): void {
    this.stopTimer();
    this.timerSubscription = interval(1000).subscribe(() => {
      if (this.emailExpiresSeconds > 0) this.emailExpiresSeconds--;
      if (this.phoneExpiresSeconds > 0) this.phoneExpiresSeconds--;
      if (this.emailResendCooldown > 0) this.emailResendCooldown--;
      if (this.phoneResendCooldown > 0) this.phoneResendCooldown--;
    });
  }

  stopTimer(): void {
    if (this.timerSubscription) {
      this.timerSubscription.unsubscribe();
      this.timerSubscription = undefined;
    }
  }

  submit(): void {
    if (!this.selectedStoreId) {
      this.errorMessage = 'Please select a branch store from the store dropdown list.';
      return;
    }
    if (!this.isFormValid) {
      if (this.strengthScore < 5) {
        this.errorMessage =
          'Password must be at least 8 characters and include uppercase, lowercase, digit, and special character.';
      } else if (!this.passwordsMatch) {
        this.errorMessage = 'Passwords do not match.';
      } else {
        this.errorMessage = 'Please fill all required fields correctly.';
      }
      return;
    }

    this.errorMessage = '';
    this.successMessage = '';
    this.isLoading = true;

    this.auth
      .register({
        name: this.name.trim(),
        email: this.email.trim(),
        phone: this.phone.trim(),
        password: this.password,
        confirmPassword: this.confirmPassword,
        role: this.role,
        store_id: this.selectedStoreId,
        store_name: this.selectedStoreName,
      })
      .subscribe({
        next: (res) => {
          this.isLoading = false;
          this.registeredUserId = res.user_id || res.user?.id || '';
          this.registeredUserEmail = res.email || res.user?.email || this.email;
          this.registeredUserPhone = res.phone || res.user?.phone || this.phone;
          this.registeredUserRole = res.role || this.role;

          this.debugEmailOtp = res.email_otp?.debug_code || '';
          this.debugPhoneOtp = res.phone_otp?.debug_code || '';

          this.emailExpiresSeconds = res.email_otp?.expires_in_seconds || 300;
          this.phoneExpiresSeconds = res.phone_otp?.expires_in_seconds || 300;
          this.emailResendCooldown = res.email_otp?.resend_cooldown_seconds || 30;
          this.phoneResendCooldown = res.phone_otp?.resend_cooldown_seconds || 30;

          this.currentStep = 'otp';
          this.startTimer();
        },
        error: (err) => {
          this.isLoading = false;
          this.errorMessage = err.message || 'Registration failed. Please check your inputs.';
        },
      });
  }

  fillEmailOtp(code: string): void {
    this.emailOtpCode = code;
  }

  fillPhoneOtp(code: string): void {
    this.phoneOtpCode = code;
  }

  verifyEmail(): void {
    if (!this.emailOtpCode || this.emailOtpCode.trim().length !== 6) {
      this.emailOtpError = 'Please enter a 6-digit numeric OTP.';
      return;
    }

    this.emailOtpError = '';
    this.emailOtpSuccess = '';
    this.isVerifyingEmail = true;

    this.auth.verifyEmailOtp(this.registeredUserId, this.emailOtpCode.trim()).subscribe({
      next: (res) => {
        this.isVerifyingEmail = false;
        this.isEmailVerified = true;
        this.emailOtpSuccess = 'Email verified successfully!';
        this.checkDualVerificationComplete(res);
      },
      error: (err) => {
        this.isVerifyingEmail = false;
        this.emailOtpError = err.message || 'Email OTP verification failed.';
      },
    });
  }

  verifyPhone(): void {
    if (!this.phoneOtpCode || this.phoneOtpCode.trim().length !== 6) {
      this.phoneOtpError = 'Please enter a 6-digit numeric OTP.';
      return;
    }

    this.phoneOtpError = '';
    this.phoneOtpSuccess = '';
    this.isVerifyingPhone = true;

    this.auth.verifyPhoneOtp(this.registeredUserId, this.phoneOtpCode.trim()).subscribe({
      next: (res) => {
        this.isVerifyingPhone = false;
        this.isPhoneVerified = true;
        this.phoneOtpSuccess = 'Phone number verified successfully!';
        this.checkDualVerificationComplete(res);
      },
      error: (err) => {
        this.isVerifyingPhone = false;
        this.phoneOtpError = err.message || 'Phone OTP verification failed.';
      },
    });
  }

  resendEmail(): void {
    if (this.emailResendCooldown > 0) return;
    this.emailOtpError = '';
    this.emailOtpSuccess = '';

    this.auth.resendEmailOtp(this.registeredUserId).subscribe({
      next: (res) => {
        this.emailExpiresSeconds = res.expires_in_seconds || 300;
        this.emailResendCooldown = res.resend_cooldown_seconds || 30;
        this.debugEmailOtp = res.debug_code || '';
        this.emailOtpSuccess = 'New 6-digit OTP dispatched to your email.';
      },
      error: (err) => {
        this.emailOtpError = err.message || 'Failed to resend email OTP.';
      },
    });
  }

  resendPhone(): void {
    if (this.phoneResendCooldown > 0) return;
    this.phoneOtpError = '';
    this.phoneOtpSuccess = '';

    this.auth.resendPhoneOtp(this.registeredUserId).subscribe({
      next: (res) => {
        this.phoneExpiresSeconds = res.expires_in_seconds || 300;
        this.phoneResendCooldown = res.resend_cooldown_seconds || 30;
        this.debugPhoneOtp = res.debug_code || '';
        this.phoneOtpSuccess = 'New 6-digit OTP dispatched to your phone.';
      },
      error: (err) => {
        this.phoneOtpError = err.message || 'Failed to resend phone OTP.';
      },
    });
  }

  private checkDualVerificationComplete(lastRes: any): void {
    if (this.isEmailVerified && this.isPhoneVerified) {
      this.stopTimer();
      if (this.role === 'agent' || this.registeredUserRole === 'agent') {
        this.currentStep = 'completed_pending';
      } else {
        this.currentStep = 'completed_customer';
        setTimeout(() => {
          const target = this.auth.getRedirectUrlForRole('customer');
          void this.router.navigate([target]);
        }, 1500);
      }
    }
  }
}
