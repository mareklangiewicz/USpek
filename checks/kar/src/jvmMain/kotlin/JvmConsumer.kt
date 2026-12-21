import pl.mareklangiewicz.uspek.USpekJUnit4Runner
import pl.mareklangiewicz.uspek.uspekTestFactory

fun runner(type: Class<*>) = USpekJUnit4Runner(type)
fun factory() = uspekTestFactory {}
