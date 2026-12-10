import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export const api = axios.create({ baseURL: `${BACKEND_URL}/api` });

export function setToken(token) {
  api.defaults.headers.common.Authorization = token ? `Bearer ${token}` : undefined;
}
