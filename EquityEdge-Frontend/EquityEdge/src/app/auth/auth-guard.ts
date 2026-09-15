import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { UserRole } from './auth';
import { AuthService } from './auth-module';

export const authGuard: CanActivateFn = (route) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  const allowedRoles = route.data?.['roles'] as UserRole[] | undefined;

  if (!auth.isAuthenticated) {
    return router.createUrlTree(['/login']);
  }

  if (!allowedRoles?.length || !auth.user) {
    return true;
  }

  return allowedRoles.includes(auth.user.role) ? true : router.createUrlTree(['/dashboard']);
};

export const guestGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);

  return auth.isAuthenticated ? router.createUrlTree(['/dashboard']) : true;
};
