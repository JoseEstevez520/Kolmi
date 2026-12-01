// The layout of a Maven project with Spring Boot, as the lesson draws it. `id` is a place a file
// can go.
export const TREE = [
  { id: 'root', name: 'tienda/', depth: 0, kind: 'folder' },
  { id: 'pom', name: 'pom.xml', depth: 1, kind: 'file', parent: 'root' },
  { id: 'src', name: 'src/', depth: 1, kind: 'folder' },
  { id: 'java', name: 'main/java/', depth: 2, kind: 'folder' },
  { id: 'package', name: 'com/ejemplo/tienda/', depth: 3, kind: 'folder' },
  { id: 'app', name: 'TiendaApplication.java', depth: 4, kind: 'file', parent: 'package' },
  { id: 'resources', name: 'main/resources/', depth: 2, kind: 'folder' },
  { id: 'properties', name: 'application.properties', depth: 3, kind: 'file', parent: 'resources' },
  { id: 'templates', name: 'templates/', depth: 3, kind: 'folder' },
  { id: 'static', name: 'static/', depth: 3, kind: 'folder' },
  { id: 'test', name: 'test/java/', depth: 2, kind: 'folder' },
  { id: 'target', name: 'target/', depth: 1, kind: 'folder' },
]
