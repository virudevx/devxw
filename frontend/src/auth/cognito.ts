import {
  AuthenticationDetails,
  CognitoUser,
  CognitoUserAttribute,
  CognitoUserPool,
  CognitoUserSession,
} from 'amazon-cognito-identity-js';

export interface AuthSession {
  email: string;
  idToken: string;
  isMock: boolean;
}

const MOCK_SESSION_KEY = 'yojana_saathi_mock_session';

const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true';
const USER_POOL_ID = import.meta.env.VITE_COGNITO_USER_POOL_ID || '';
const CLIENT_ID = import.meta.env.VITE_COGNITO_CLIENT_ID || '';

function getUserPool(): CognitoUserPool | null {
  if (USE_MOCKS || !USER_POOL_ID || !CLIENT_ID) {
    return null;
  }
  return new CognitoUserPool({
    UserPoolId: USER_POOL_ID,
    ClientId: CLIENT_ID,
  });
}

export function isCognitoConfigured(): boolean {
  return Boolean(!USE_MOCKS && USER_POOL_ID && CLIENT_ID);
}

export async function getCurrentSession(): Promise<AuthSession | null> {
  const pool = getUserPool();
  if (!pool) {
    const raw = localStorage.getItem(MOCK_SESSION_KEY);
    return raw ? (JSON.parse(raw) as AuthSession) : null;
  }

  const user = pool.getCurrentUser();
  if (!user) return null;

  return new Promise((resolve) => {
    user.getSession((err: Error | null, session: CognitoUserSession | null) => {
      if (err || !session || !session.isValid()) {
        resolve(null);
        return;
      }
      resolve({
        email: session.getIdToken().payload.email || user.getUsername(),
        idToken: session.getIdToken().getJwtToken(),
        isMock: false,
      });
    });
  });
}

export async function signIn(email: string, password: string): Promise<AuthSession> {
  const pool = getUserPool();
  if (!pool) {
    const cleanEmail = email.trim() || 'rajesh.demo@college.edu.in';
    const session: AuthSession = {
      email: cleanEmail,
      idToken:
        cleanEmail.toLowerCase() === 'rajesh.demo@college.edu.in'
          ? 'mock-jwt-token'
          : `mock-jwt-user:${cleanEmail.toLowerCase()}`,
      isMock: true,
    };
    localStorage.setItem(MOCK_SESSION_KEY, JSON.stringify(session));
    return session;
  }

  const user = new CognitoUser({ Username: email.trim(), Pool: pool });
  const authDetails = new AuthenticationDetails({
    Username: email.trim(),
    Password: password,
  });

  return new Promise((resolve, reject) => {
    user.authenticateUser(authDetails, {
      onSuccess: (session) => {
        resolve({
          email: email.trim(),
          idToken: session.getIdToken().getJwtToken(),
          isMock: false,
        });
      },
      onFailure: (err) => reject(err),
    });
  });
}

export async function signUp(email: string, password: string): Promise<{ needsConfirmation: boolean }> {
  const pool = getUserPool();
  if (!pool) {
    return { needsConfirmation: false };
  }

  const attributes = [
    new CognitoUserAttribute({ Name: 'email', Value: email.trim() }),
  ];

  return new Promise((resolve, reject) => {
    pool.signUp(email.trim(), password, attributes, [], (err, result) => {
      if (err) {
        reject(err);
        return;
      }
      resolve({ needsConfirmation: !result?.userConfirmed });
    });
  });
}

export async function confirmSignUp(email: string, code: string): Promise<void> {
  const pool = getUserPool();
  if (!pool) return;

  const user = new CognitoUser({ Username: email.trim(), Pool: pool });
  return new Promise((resolve, reject) => {
    user.confirmRegistration(code.trim(), true, (err) => {
      if (err) {
        reject(err);
        return;
      }
      resolve();
    });
  });
}

export function signOut(): void {
  localStorage.removeItem(MOCK_SESSION_KEY);
  const pool = getUserPool();
  const user = pool?.getCurrentUser();
  user?.signOut();
}
