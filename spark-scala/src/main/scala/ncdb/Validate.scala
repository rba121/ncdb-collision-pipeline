// UNTESTED SKETCH. Mirrors pipeline/ncdb.py status() and tag_rejections() INCLUDING the normalisation,
// the '*' status and the unpadded domains. Compile with sbt, then compare counts with the PySpark output.
package ncdb

import org.apache.spark.sql.{Column, DataFrame}
import org.apache.spark.sql.expressions.Window
import org.apache.spark.sql.functions._

object Validate {
  val Unknown = Seq("U", "UU", "UUUU"); val NotProvided = Seq("X", "XX", "XXXX")
  val Other = Seq("Q", "QQ"); val NotApplicable = Seq("N", "NN", "NNNN")

  def normalise(df: DataFrame, cols: Seq[String]): DataFrame =
    cols.filter(_ != "C_CASE").foldLeft(df) { (d, c) =>
      d.withColumn(c, regexp_replace(when(trim(col(c)) === "", lit(null)).otherwise(trim(col(c))), "^0+(?=[0-9])", ""))
    }

  def status(field: String): Column = {
    val v = upper(col(field))
    when(v.isNull, "missing").when(v.isin(Unknown: _*), "unknown")
      .when(v.isin(NotProvided: _*), "not_provided").when(v.isin(Other: _*), "other")
      .when(v.isin(NotApplicable: _*), "not_applicable").when(v.rlike("^\\*+$"), "unlisted_symbol")
      .otherwise("known")
  }

  val Domain: Map[String, Seq[String]] = Map(
    "C_MNTH" -> (1 to 12).map(_.toString), "C_WDAY" -> (1 to 7).map(_.toString),
    "C_HOUR" -> (0 to 23).map(_.toString), "C_SEV" -> Seq("1", "2"),
    "C_WTHR" -> (1 to 7).map(_.toString), "C_RSUR" -> (1 to 9).map(_.toString),
    "P_ISEV" -> Seq("1", "2", "3"), "P_USER" -> (1 to 5).map(_.toString), "P_SEX" -> Seq("F", "M"))

  def tagRejections(df: DataFrame, year: String): DataFrame = {
    val checks: Seq[(Column, String)] =
      Seq((col("C_CASE").isNull, "missing_case_id"),
          (coalesce(col("C_YEAR") =!= lit(year), lit(true)), "year_mismatch")) ++
      Domain.toSeq.map { case (f, ok) => ((status(f) === "known") && !col(f).isin(ok: _*), s"invalid_code_$f") }
    val own = checks.tail.foldLeft(when(checks.head._1, checks.head._2)) { case (acc, (c, n)) => acc.when(c, n) }
    val withOwn = df.withColumn("own_reason", own)
    val caseBad = max(when(col("own_reason").isNotNull, 1).otherwise(0)).over(Window.partitionBy("C_CASE"))
    withOwn.withColumn("reject_reason",
      coalesce(col("own_reason"), when(caseBad === 1, lit("case_has_invalid_row")))).drop("own_reason")
  }
}
