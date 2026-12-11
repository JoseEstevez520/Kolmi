import { api } from './api.js'

// The calls of the Routes module, by name.
export const listRoutes = () => api.listRoutes()
export const getRoute = (routeId) => api.getRoute(routeId)
export const getPage = (pageId) => api.getRoutePage(pageId)
export const postResult = (args) => api.postRouteResult(args)
export const completePage = (pageId) => api.completeRoutePage(pageId)
export const getLeaderboard = (routeId) => api.getRouteLeaderboard(routeId)
export const setLeaderboardEnabled = (enabled) => api.setLeaderboard(enabled)
export const createCourse = (args) => api.createCourse(args)
export const getCourseRun = (runId) => api.getCourseRun(runId)
