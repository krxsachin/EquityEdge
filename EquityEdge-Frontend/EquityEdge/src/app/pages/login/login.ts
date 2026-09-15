import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../auth/auth-module';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrls: ['./login.css'],
})
export class LoginComponent implements OnInit {
  loginMode: 'email' | 'phone' = 'email';
  email = '';
  phone = '';
  password = '';
  showPassword = false;
  rememberMe = false;
  isLoading = false;
  errorMessage = '';
  unverifiedUserId = '';
  showForgotPasswordModal = false;

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router,
  ) {}

  ngOnInit(): void {
    const remembered = this.auth.getRememberedIdentifier();
    if (remembered) {
      this.rememberMe = true;
      if (remembered.includes('@')) {
        this.loginMode = 'email';
        this.email = remembered;
      } else {
        this.loginMode = 'phone';
        this.phone = remembered;
      }
    }
  }

  setMode(mode: 'email' | 'phone'): void {
    this.loginMode = mode;
    this.errorMessage = '';
  }

  submit(): void {
    const identifier = this.loginMode === 'email' ? this.email.trim() : this.phone.trim();
    if (!identifier || !this.password) {
      this.errorMessage = `Please enter your ${this.loginMode === 'email' ? 'Institutional Email' : 'Phone Number'} and Password.`;
      return;
    }

    this.errorMessage = '';
    this.unverifiedUserId = '';
    this.isLoading = true;

    this.auth.login(identifier, this.password, this.rememberMe).subscribe({
      next: (user) => {
        this.isLoading = false;
        const target = this.auth.getRedirectUrlForRole(user.role);
        void this.router.navigate([target]);
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.message || 'Login failed. Please verify credentials.';
        if (err.requires_verification || err.message?.includes('verification required')) {
          this.unverifiedUserId = err.user_id || 'unverified';
        }
      },
    });
  }

  openForgotPassword(): void {
    this.showForgotPasswordModal = true;
  }

  closeForgotPassword(): void {
    this.showForgotPasswordModal = false;
  }
}

