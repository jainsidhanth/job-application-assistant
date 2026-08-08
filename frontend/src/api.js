import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";
export const API = `${BACKEND_URL}/api`;
const client = axios.create({ baseURL: API });

export const api = {
  getProfile: () => client.get("/profile").then((r) => r.data),
  updateProfile: (payload) => client.put("/profile", payload).then((r) => r.data),
  uploadResumeTemplate: (file) => {
    const form = new FormData();
    form.append("file", file);
    return client
      .post("/profile/resume-template", form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },

  discover: (payload) => client.post("/discover", payload).then((r) => r.data),
  getJobs: (params) => client.get("/jobs", { params }).then((r) => r.data),
  getJob: (id) => client.get(`/jobs/${id}`).then((r) => r.data),

  createApplication: (payload) => client.post("/applications", payload).then((r) => r.data),
  getApplications: (params) => client.get("/applications", { params }).then((r) => r.data),
  getApplication: (id) => client.get(`/applications/${id}`).then((r) => r.data),
  updateApplication: (id, payload) => client.patch(`/applications/${id}`, payload).then((r) => r.data),
  generateResume: (id) => client.post(`/applications/${id}/generate/resume`).then((r) => r.data),
  generateCoverLetter: (id) => client.post(`/applications/${id}/generate/cover-letter`).then((r) => r.data),
  saveResumeEdit: (id, payload) => client.put(`/applications/${id}/resume`, payload).then((r) => r.data),
  saveCoverLetterEdit: (id, payload) => client.put(`/applications/${id}/cover-letter`, payload).then((r) => r.data),
  downloadUrl: (appId, docType) => `${API}/applications/${appId}/download/${docType}`,

  getStats: () => client.get("/stats").then((r) => r.data),

  setContact: (id, payload) => client.post(`/applications/${id}/contact`, payload).then((r) => r.data),
  findContact: (id) => client.post(`/applications/${id}/find-contact`).then((r) => r.data),
  generateOutreach: (id) => client.post(`/applications/${id}/generate/outreach`).then((r) => r.data),
  markOutreachSent: (id) => client.post(`/applications/${id}/outreach/mark-sent`).then((r) => r.data),

  importConnections: (file) => {
    const form = new FormData();
    form.append("file", file);
    return client
      .post("/connections/import", form, { headers: { "Content-Type": "multipart/form-data" } })
      .then((r) => r.data);
  },
  getConnections: (params) => client.get("/connections", { params }).then((r) => r.data),
  matchReferral: (id) => client.post(`/applications/${id}/referral/match`).then((r) => r.data),
  generateReferral: (id, connectionId) =>
    client.post(`/applications/${id}/referral/generate`, { connection_id: connectionId }).then((r) => r.data),
  markReferralAsked: (id) => client.post(`/applications/${id}/referral/mark-asked`).then((r) => r.data),

  addInterviewRound: (id, payload) => client.post(`/applications/${id}/interview/round`, payload).then((r) => r.data),
  updateInterviewRound: (id, roundId, payload) =>
    client.patch(`/applications/${id}/interview/round/${roundId}`, payload).then((r) => r.data),
  generateInterviewPrep: (id) => client.post(`/applications/${id}/interview/generate-prep`).then((r) => r.data),
};
