// UNTESTED SKETCH: could not be compiled in my sandbox (no access to Maven repositories).
ThisBuild / scalaVersion := "2.12.18"
lazy val root = (project in file(".")).settings(name := "ncdb-pipeline",
  libraryDependencies += "org.apache.spark" %% "spark-sql" % "3.5.1")
